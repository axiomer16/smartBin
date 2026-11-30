/** Mêmes valeurs que l'enum Role du frontend. */
export enum Role {
  /** Responsable du service de collecte + agents d'organisation des tournées (table admin) */
  Admin = 'ADMIN',
  Chauffeur = 'CHAUFFEUR',
  Citoyen = 'CITOYEN',
}

/** Utilisateur connecté renvoyé au frontend. */
export interface Profile {
  /** id de la ligne dans la table admin ou citoyen (selon le rôle) */
  id: number;
  email: string;
  nom: string;
  prenom: string | null;
  role: Role;
}
