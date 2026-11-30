import { Routes } from '@angular/router';
import { roleGuard } from './auth/guards/role.guard';
import { Role } from './auth/models/role';

export const routes: Routes = [
  { path: 'auth', loadChildren: () => import('./auth/auth.routes').then(m => m.AUTH_ROUTES) },
  {
    // Admin : responsable du service de collecte + agents d'organisation des tournées
    path: 'admin',
    canMatch: [roleGuard(Role.Admin)],
    loadChildren: () => import('./admin/admin.routes').then(m => m.ADMIN_ROUTES),
  },
  {
    path: 'chauffeur',
    canMatch: [roleGuard(Role.Chauffeur)],
    loadChildren: () => import('./chauffeur/chauffeur.routes').then(m => m.CHAUFFEUR_ROUTES),
  },
  {
    // Citoyens : accès indirect (signalements, consultation), sans guard
    path: 'citoyen',
    loadChildren: () => import('./citoyen/citoyen.routes').then(m => m.CITOYEN_ROUTES),
  },
  { path: '', redirectTo: 'auth/login', pathMatch: 'full' },
  { path: '**', redirectTo: 'auth/login' },
];
