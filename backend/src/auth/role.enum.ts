/** Mêmes valeurs que l'enum Role du frontend. */
export enum Role {
  Responsable = 'RESPONSABLE',
  Chauffeur = 'CHAUFFEUR',
  AgentTournee = 'AGENT_TOURNEE',
  Citoyen = 'CITOYEN',
}

/** Utilisateur connecté renvoyé au frontend. */
export interface Profile {
  /** id de la ligne dans la table citoyen */
  id: number;
  email: string;
  nom: string;
  prenom: string | null;
  role: Role;
}
