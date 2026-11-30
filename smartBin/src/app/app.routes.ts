import { Routes } from '@angular/router';
import { roleGuard } from './auth/guards/role.guard';
import { Role } from './auth/models/role';

export const routes: Routes = [
  { path: 'auth', loadChildren: () => import('./auth/auth.routes').then(m => m.AUTH_ROUTES) },
  {
    path: 'responsable',
    canMatch: [roleGuard(Role.Responsable)],
    loadChildren: () => import('./responsable/responsable.routes').then(m => m.RESPONSABLE_ROUTES),
  },
  {
    path: 'chauffeur',
    canMatch: [roleGuard(Role.Chauffeur)],
    loadChildren: () => import('./chauffeur/chauffeur.routes').then(m => m.CHAUFFEUR_ROUTES),
  },
  {
    path: 'agent-tournee',
    canMatch: [roleGuard(Role.AgentTournee)],
    loadChildren: () => import('./agent-tournee/agent-tournee.routes').then(m => m.AGENT_TOURNEE_ROUTES),
  },
  {
    // Citoyens : accès indirect (signalements, consultation), sans guard
    path: 'citoyen',
    loadChildren: () => import('./citoyen/citoyen.routes').then(m => m.CITOYEN_ROUTES),
  },
  { path: '', redirectTo: 'auth/login', pathMatch: 'full' },
  { path: '**', redirectTo: 'auth/login' },
];
