import { HttpClient, HttpErrorResponse } from '@angular/common/http';
import { Injectable, computed, inject, signal } from '@angular/core';
import { firstValueFrom } from 'rxjs';
import { API_URL } from '../../core/api.config';
import { AuthSession, Role, User } from '../models/role';

const STORAGE_KEY = 'smartbin_session';

/** Authentification via le backend NestJS (table citoyen dans Supabase). */
@Injectable({ providedIn: 'root' })
export class AuthService {
  private readonly http = inject(HttpClient);
  private readonly _session = signal<AuthSession | null>(this.restore());

  readonly user = computed<User | null>(() => this._session()?.user ?? null);
  readonly isLoggedIn = computed(() => this._session() !== null);
  readonly role = computed(() => this.user()?.role ?? null);
  readonly accessToken = computed(() => this._session()?.accessToken ?? null);

  /** Lève une Error avec un message affichable en cas d'échec. */
  async login(email: string, password: string): Promise<User> {
    return this.authenticate('login', { email, password });
  }

  /** Crée un compte Citoyen puis connecte l'utilisateur. */
  async register(email: string, nom: string, prenom: string, password: string): Promise<User> {
    return this.authenticate('register', { email, nom, prenom, password });
  }

  logout(): void {
    localStorage.removeItem(STORAGE_KEY);
    this._session.set(null);
  }

  hasRole(...roles: Role[]): boolean {
    const r = this.role();
    return r !== null && roles.includes(r);
  }

  private async authenticate(path: 'login' | 'register', body: object): Promise<User> {
    try {
      const session = await firstValueFrom(
        this.http.post<AuthSession>(`${API_URL}/auth/${path}`, body),
      );
      localStorage.setItem(STORAGE_KEY, JSON.stringify(session));
      this._session.set(session);
      return session.user;
    } catch (err) {
      throw new Error(this.errorMessage(err));
    }
  }

  private errorMessage(err: unknown): string {
    if (!(err instanceof HttpErrorResponse)) return 'Une erreur inattendue est survenue.';
    if (err.status === 0) return 'Serveur injoignable. Vérifiez que le backend est démarré.';
    const msg = err.error?.message;
    if (Array.isArray(msg)) return msg.join(' ');
    return typeof msg === 'string' ? msg : 'Une erreur est survenue.';
  }

  private restore(): AuthSession | null {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (!raw) return null;
    try {
      return JSON.parse(raw) as AuthSession;
    } catch {
      return null;
    }
  }
}
