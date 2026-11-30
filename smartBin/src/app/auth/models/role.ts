export enum Role {
  Responsable = 'RESPONSABLE',     // Responsable du service de collecte
  Chauffeur = 'CHAUFFEUR',         // Chauffeurs
  AgentTournee = 'AGENT_TOURNEE',  // Agents chargés de l'organisation des tournées
  Citoyen = 'CITOYEN',             // Citoyens (accès indirect)
}

export interface User {
  role: Role;
  nom?: string;
  prenom?: string;
}

/** Compte citoyen créé via la page d'inscription. */
export interface CitizenAccount {
  nom: string;
  prenom: string;
}

/**
 * Comptes de démonstration : l'email détermine le rôle (et donc l'interface).
 * TODO: à remplacer par la réponse du backend NestJS.
 */
export const DEMO_ACCOUNTS: Record<string, Role> = {
  'responsable@smartbin.com': Role.Responsable,
  'chauffeur@smartbin.com': Role.Chauffeur,
  'agent@smartbin.com': Role.AgentTournee,
  'citoyen@smartbin.com': Role.Citoyen,
};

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
