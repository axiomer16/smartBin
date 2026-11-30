import { inject } from '@angular/core';
import { CanMatchFn, Router } from '@angular/router';
import { AuthService } from '../services/auth.service';
import { ROLE_HOME, Role } from '../models/role';

/** Autorise l'accès uniquement aux utilisateurs connectés ayant l'un des rôles donnés. */
export function roleGuard(...roles: Role[]): CanMatchFn {
  return () => {
    const auth = inject(AuthService);
    const router = inject(Router);

    if (!auth.isLoggedIn()) return router.createUrlTree(['/auth/login']);
    if (auth.hasRole(...roles)) return true;

    // Connecté mais mauvais rôle : renvoyer vers son propre espace
    return router.createUrlTree([ROLE_HOME[auth.role()!]]);
  };
}
