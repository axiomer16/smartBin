import { Routes } from '@angular/router';

export const AGENT_TOURNEE_ROUTES: Routes = [
  { path: '', loadComponent: () => import('./dashboard/dashboard').then(m => m.AgentTourneeDashboard) },
];
