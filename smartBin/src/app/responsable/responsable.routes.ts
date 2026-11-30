import { Routes } from '@angular/router';

export const RESPONSABLE_ROUTES: Routes = [
  { path: '', loadComponent: () => import('./dashboard/dashboard').then(m => m.ResponsableDashboard) },
];
