import { Injectable, computed, signal } from '@angular/core';
import { CitizenAccount, DEMO_ACCOUNTS, Role, User } from '../models/role';

const STORAGE_KEY = 'smartbin_user';
const ACCOUNTS_KEY = 'smartbin_citizen_accounts';

@Injectable({ providedIn: 'root' })
export class AuthService {
  private readonly _user = signal<User | null>(this.restore());

  readonly user = this._user.asReadonly();
  readonly isLoggedIn = computed(() => this._user() !== null);
  readonly role = computed(() => this._user()?.role ?? null);

  /**
   * Le rôle est déduit de l'email :
   *  - comptes de démonstration (un par rôle),
   *  - comptes créés via l'inscription (toujours Citoyen).
   * Aucune vérification du mot de passe : toute valeur non vide est acceptée.
   * Retourne null si l'email ne correspond à aucun compte.
   * TODO: remplacer par un appel HTTP au backend NestJS (POST /auth/login)
   */
  login(email: string, _password: string): User | null {
    const key = this.normalize(email);
    const citizen = this.citizenAccounts()[key];

    let user: User;
    if (DEMO_ACCOUNTS[key]) user = { role: DEMO_ACCOUNTS[key] };
    else if (citizen) user = { role: Role.Citoyen, nom: citizen.nom, prenom: citizen.prenom };
    else return null;

    localStorage.setItem(STORAGE_KEY, JSON.stringify(user));
    this._user.set(user);
    return user;
  }

  /**
   * Crée un compte Citoyen puis connecte l'utilisateur.
   * Retourne null si un compte existe déjà avec cet email.
   * TODO: remplacer par un appel HTTP au backend NestJS (POST /auth/register)
   */
  register(email: string, nom: string, prenom: string, password: string): User | null {
    const key = this.normalize(email);
    const accounts = this.citizenAccounts();
    if (DEMO_ACCOUNTS[key] || accounts[key]) return null;

    accounts[key] = { nom: nom.trim(), prenom: prenom.trim() };
    localStorage.setItem(ACCOUNTS_KEY, JSON.stringify(accounts));
    return this.login(key, password);
  }

  logout(): void {
    localStorage.removeItem(STORAGE_KEY);
    this._user.set(null);
  }

  hasRole(...roles: Role[]): boolean {
    const r = this.role();
    return r !== null && roles.includes(r);
  }

  private citizenAccounts(): Record<string, CitizenAccount> {
    const raw = localStorage.getItem(ACCOUNTS_KEY);
    return raw ? (JSON.parse(raw) as Record<string, CitizenAccount>) : {};
  }

  private normalize(email: string): string {
    return email.trim().toLowerCase();
  }

  private restore(): User | null {
    const raw = localStorage.getItem(STORAGE_KEY);
    return raw ? (JSON.parse(raw) as User) : null;
  }
}
