import { HttpErrorResponse, HttpInterceptorFn } from '@angular/common/http';
import { inject } from '@angular/core';
import { Router } from '@angular/router';
import { catchError, throwError } from 'rxjs';
import { API_URL } from '../../core/api.config';
import { AuthService } from '../services/auth.service';

/**
 * Ajoute le token du backend aux appels vers l'API.
 * Sur un 401 (token expiré ou invalide), déconnecte et renvoie vers la connexion.
 */
export const authInterceptor: HttpInterceptorFn = (req, next) => {
  const auth = inject(AuthService);
  const router = inject(Router);

  const isApi = req.url.startsWith(API_URL);
  const isAuthCall = /\/auth\/(login|register)$/.test(req.url);
  if (!isApi || isAuthCall) return next(req);

  const token = auth.accessToken();
  const authReq = token ? req.clone({ setHeaders: { Authorization: `Bearer ${token}` } }) : req;

  return next(authReq).pipe(
    catchError((err: unknown) => {
      if (err instanceof HttpErrorResponse && err.status === 401) {
        auth.logout();
        router.navigateByUrl('/auth/login');
      }
      return throwError(() => err);
    }),
  );
};
