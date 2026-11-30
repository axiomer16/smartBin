import { Routes } from '@angular/router';

export const CHAUFFEUR_ROUTES: Routes = [
  { path: '', loadComponent: () => import('./dashboard/dashboard').then(m => m.ChauffeurDashboard) },
];
