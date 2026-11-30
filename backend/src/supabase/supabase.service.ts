import { Injectable } from '@nestjs/common';
import type { SupabaseClient } from '@supabase/supabase-js';
import { createAdminClient } from '@supabase/server/core';

/**
 * Accès à la base Supabase depuis le backend, avec la clé secrète
 * (SUPABASE_URL et SUPABASE_SECRET_KEY lus depuis .env).
 * Ce client contourne la RLS : à n'utiliser que côté serveur.
 */
@Injectable()
export class SupabaseService {
  private adminClient?: SupabaseClient;

  get admin(): SupabaseClient {
    this.adminClient ??= createAdminClient();
    return this.adminClient;
  }
}
