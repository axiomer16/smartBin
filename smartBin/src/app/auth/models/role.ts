export enum Role {
  Admin = 'ADMIN',                 // Responsable du service de collecte + agents d'organisation des tournées (table admin)
  Chauffeur = 'CHAUFFEUR',         // Chauffeurs
  Citoyen = 'CITOYEN',             // Citoyens (accès indirect)
}

/** Utilisateur connecté (ligne de la table admin ou citoyen dans Supabase). */
export interface User {
  /** id de la ligne dans la table admin ou citoyen (selon le rôle) */
  id: number;
  email: string;
  role: Role;
  nom: string;
  prenom: string | null;
}

/** Réponse de POST /auth/login et /auth/register. */
export interface AuthSession {
  accessToken: string;
  user: User;
}

/** Libellés affichés dans la liste déroulante de connexion. */
export const ROLE_LABELS: Record<Role, string> = {
  [Role.Admin]: 'Admin',
  [Role.Chauffeur]: 'Chauffeur',
  [Role.Citoyen]: 'Citoyen',
};

/** Route d'accueil associée à chaque rôle après connexion. */
export const ROLE_HOME: Record<Role, string> = {
  [Role.Admin]: '/admin',
  [Role.Chauffeur]: '/chauffeur',
  [Role.Citoyen]: '/citoyen',
};
