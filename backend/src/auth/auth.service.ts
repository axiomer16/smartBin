import {
  ConflictException,
  Injectable,
  InternalServerErrorException,
  UnauthorizedException,
} from '@nestjs/common';
import { JwtService } from '@nestjs/jwt';
import { SupabaseService } from '../supabase/supabase.service';
import { LoginDto, RegisterDto } from './dto/auth.dto';
import { Profile, Role } from './role.enum';

export interface AuthResponse {
  accessToken: string;
  user: Profile;
}

/** Contenu du token JWT émis par le backend. */
export interface JwtPayload {
  sub: number;
  email: string;
  role: Role;
}

/** Ligne d'une table de comptes (admin, chauffeur, citoyen : mêmes colonnes). */
interface CitoyenRow {
  id: number;
  nom: string;
  prenom: string | null;
  email: string | null;
  motdepasse: string | null;
  /** Absente pour les citoyens ; false = compte désactivé par un admin. */
  actif?: boolean | null;
}

const TABLE = 'citoyen';
const COLUMNS = 'id, nom, prenom, email, motdepasse';
/** Lecture de toutes les colonnes : la colonne actif n'existe pas dans toutes les tables. */
const READ_COLUMNS = '*';

/** Table Supabase associée à chaque rôle. */
const ROLE_TABLES: Partial<Record<Role, string>> = {
  [Role.Admin]: 'admin',
  [Role.Chauffeur]: 'chauffeur',
  [Role.Citoyen]: TABLE,
};

/** Ordre de recherche à la connexion : le premier rôle trouvé l'emporte. */
const LOGIN_ORDER: Role[] = [Role.Admin, Role.Chauffeur, Role.Citoyen];

/**
 * Authentification directe sur les tables public.admin, public.chauffeur et public.citoyen de Supabase :
 * - le rôle dépend de la table où se trouve le compte (admin → ADMIN, chauffeur → CHAUFFEUR, citoyen → CITOYEN) ;
 * - inscription : insertion d'une ligne (mot de passe stocké en clair) ;
 * - connexion : vérification du mot de passe dans cette table ;
 * - session : token JWT signé par le backend (JWT_SECRET).
 */
@Injectable()
export class AuthService {
  constructor(
    private readonly supabase: SupabaseService,
    private readonly jwt: JwtService,
  ) {}

  async register(dto: RegisterDto): Promise<AuthResponse> {
    const email = this.normalize(dto.email);

    if (await this.findAccount(email)) {
      throw new ConflictException('Un compte existe déjà avec cet email.');
    }

    const { data, error } = await this.supabase.admin
      .from(TABLE)
      .insert({
        nom: dto.nom.trim(),
        prenom: dto.prenom.trim(),
        email,
        // ⚠ Mot de passe stocké EN CLAIR (choix volontaire pour le projet).
        // Pour de vrais utilisateurs, utiliser plutôt : await hash(dto.password, 10)
        motdepasse: dto.password,
      })
      .select(COLUMNS)
      .single<CitoyenRow>();

    if (error) {
      throw new InternalServerErrorException(
        `Impossible de créer le compte : ${error.message}`,
      );
    }
    return this.toResponse(data, Role.Citoyen);
  }

  async login({ email, password }: LoginDto): Promise<AuthResponse> {
    const account = await this.findAccount(this.normalize(email));
    if (!account || !this.passwordMatches(account.row, password)) {
      this.invalidCredentials();
    }
    if (account.row.actif === false) this.disabled();
    return this.toResponse(account.row, account.role);
  }

  /** Vérifie un token et renvoie l'utilisateur à jour (utilisé par le guard). */
  async verifyToken(token: string): Promise<Profile> {
    let payload: JwtPayload;
    try {
      payload = await this.jwt.verifyAsync<JwtPayload>(token);
    } catch {
      throw new UnauthorizedException('Session invalide ou expirée.');
    }

    // L'id n'est unique que dans sa table : on choisit la table selon le rôle du token.
    const role = payload.role;
    const table = ROLE_TABLES[role];
    if (!table) throw new UnauthorizedException('Session invalide ou expirée.');

    const { data, error } = await this.supabase.admin
      .from(table)
      .select(READ_COLUMNS)
      .eq('id', payload.sub)
      .maybeSingle<CitoyenRow>();

    if (error) throw new InternalServerErrorException(error.message);
    if (!data) throw new UnauthorizedException('Compte introuvable.');
    // Un compte désactivé perd immédiatement l'accès, même avec une session ouverte
    if (data.actif === false) this.disabled();
    return this.toProfile(data, role);
  }

  private passwordMatches(row: CitoyenRow, password: string): boolean {
    return row.motdepasse != null && row.motdepasse === password;
  }

  private invalidCredentials(): never {
    throw new UnauthorizedException('Email ou mot de passe incorrect.');
  }

  private disabled(): never {
    throw new UnauthorizedException(
      'Ce compte est désactivé. Contactez un administrateur.',
    );
  }

  /** Cherche l'email dans chaque table, dans l'ordre LOGIN_ORDER. */
  private async findAccount(
    email: string,
  ): Promise<{ row: CitoyenRow; role: Role } | null> {
    for (const role of LOGIN_ORDER) {
      const row = await this.findByEmail(email, ROLE_TABLES[role]!);
      if (row) return { row, role };
    }
    return null;
  }

  private async findByEmail(
    email: string,
    table: string,
  ): Promise<CitoyenRow | null> {
    const { data, error } = await this.supabase.admin
      .from(table)
      .select(READ_COLUMNS)
      .eq('email', email)
      .limit(1)
      .maybeSingle<CitoyenRow>();

    if (error) throw new InternalServerErrorException(error.message);
    return data;
  }

  private async toResponse(row: CitoyenRow, role: Role): Promise<AuthResponse> {
    const user = this.toProfile(row, role);
    const payload: JwtPayload = {
      sub: user.id,
      email: user.email,
      role: user.role,
    };
    return { accessToken: await this.jwt.signAsync(payload), user };
  }

  private toProfile(row: CitoyenRow, role: Role): Profile {
    return {
      id: row.id,
      email: row.email ?? '',
      nom: row.nom,
      prenom: row.prenom,
      role,
    };
  }

  private normalize(email: string): string {
    return email.trim().toLowerCase();
  }
}
