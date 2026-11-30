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

/** Ligne de la table public.citoyen. */
interface CitoyenRow {
  id: number;
  nom: string;
  prenom: string | null;
  email: string | null;
  motdepasse: string | null;
}

const TABLE = 'citoyen';
const COLUMNS = 'id, nom, prenom, email, motdepasse';

/**
 * Authentification directe sur la table public.citoyen de Supabase :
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

    if (await this.findByEmail(email)) {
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
    return this.toResponse(data);
  }

  async login({ email, password }: LoginDto): Promise<AuthResponse> {
    const citoyen = await this.findByEmail(this.normalize(email));
    const ok = citoyen?.motdepasse != null && citoyen.motdepasse === password;

    if (!citoyen || !ok) {
      throw new UnauthorizedException('Email ou mot de passe incorrect.');
    }
    return this.toResponse(citoyen);
  }

  /** Vérifie un token et renvoie l'utilisateur à jour (utilisé par le guard). */
  async verifyToken(token: string): Promise<Profile> {
    let payload: JwtPayload;
    try {
      payload = await this.jwt.verifyAsync<JwtPayload>(token);
    } catch {
      throw new UnauthorizedException('Session invalide ou expirée.');
    }

    const { data, error } = await this.supabase.admin
      .from(TABLE)
      .select(COLUMNS)
      .eq('id', payload.sub)
      .maybeSingle<CitoyenRow>();

    if (error) throw new InternalServerErrorException(error.message);
    if (!data) throw new UnauthorizedException('Compte introuvable.');
    return this.toProfile(data);
  }

  private async findByEmail(email: string): Promise<CitoyenRow | null> {
    const { data, error } = await this.supabase.admin
      .from(TABLE)
      .select(COLUMNS)
      .eq('email', email)
      .limit(1)
      .maybeSingle<CitoyenRow>();

    if (error) throw new InternalServerErrorException(error.message);
    return data;
  }

  private async toResponse(row: CitoyenRow): Promise<AuthResponse> {
    const user = this.toProfile(row);
    const payload: JwtPayload = {
      sub: user.id,
      email: user.email,
      role: user.role,
    };
    return { accessToken: await this.jwt.signAsync(payload), user };
  }

  private toProfile(row: CitoyenRow): Profile {
    return {
      id: row.id,
      email: row.email ?? '',
      nom: row.nom,
      prenom: row.prenom,
      role: Role.Citoyen,
    };
  }

  private normalize(email: string): string {
    return email.trim().toLowerCase();
  }
}
