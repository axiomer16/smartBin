export enum Role {
  Responsable = 'RESPONSABLE',     // Responsable du service de collecte
  Chauffeur = 'CHAUFFEUR',         // Chauffeurs
  AgentTournee = 'AGENT_TOURNEE',  // Agents chargés de l'organisation des tournées
  Citoyen = 'CITOYEN',             // Citoyens (accès indirect)
}

/** Utilisateur connecté (ligne de la table citoyen dans Supabase). */
export interface User {
  /** id de la ligne dans la table citoyen */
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
  [Role.Responsable]: 'Responsable du service de collecte',
  [Role.Chauffeur]: 'Chauffeur',
  [Role.AgentTournee]: "Agent d'organisation des tournées",
  [Role.Citoyen]: 'Citoyen',
};

/** Route d'accueil associée à chaque rôle après connexion. */
export const ROLE_HOME: Record<Role, string> = {
  [Role.Responsable]: '/responsable',
  [Role.Chauffeur]: '/chauffeur',
  [Role.AgentTournee]: '/agent-tournee',
  [Role.Citoyen]: '/citoyen',
};
