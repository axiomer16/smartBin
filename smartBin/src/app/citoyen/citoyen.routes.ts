import { Routes } from '@angular/router';

export const CITOYEN_ROUTES: Routes = [
  { path: '', loadComponent: () => import('./accueil/accueil').then(m => m.CitoyenAccueil) },
];
