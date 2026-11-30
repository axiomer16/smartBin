import {
  CanActivate,
  ExecutionContext,
  ForbiddenException,
  Injectable,
  SetMetadata,
  UnauthorizedException,
  createParamDecorator,
} from '@nestjs/common';
import { Reflector } from '@nestjs/core';
import type { Request } from 'express';
import { AuthService } from './auth.service';
import { Profile, Role } from './role.enum';

const ROLES_KEY = 'roles';

/** Restreint une route aux rôles donnés (à combiner avec JwtAuthGuard). */
export const Roles = (...roles: Role[]) => SetMetadata(ROLES_KEY, roles);

export interface AuthenticatedRequest extends Request {
  user: Profile;
}

/** Injecte l'utilisateur connecté dans un handler. */
export const CurrentUser = createParamDecorator(
  (_data: unknown, ctx: ExecutionContext): Profile =>
    ctx.switchToHttp().getRequest<AuthenticatedRequest>().user,
);

/**
 * Vérifie le token (header Authorization: Bearer <token>) émis par le backend,
 * charge l'utilisateur, puis contrôle le rôle si @Roles() est présent.
 */
@Injectable()
export class JwtAuthGuard implements CanActivate {
  constructor(
    private readonly reflector: Reflector,
    private readonly auth: AuthService,
  ) {}

  async canActivate(context: ExecutionContext): Promise<boolean> {
    const req = context.switchToHttp().getRequest<AuthenticatedRequest>();
    const header = req.headers.authorization ?? '';
    if (!header.startsWith('Bearer ')) {
      throw new UnauthorizedException('Non authentifié');
    }

    req.user = await this.auth.verifyToken(header.slice(7).trim());

    const roles = this.reflector.getAllAndOverride<Role[] | undefined>(
      ROLES_KEY,
      [context.getHandler(), context.getClass()],
    );
    if (roles?.length && !roles.includes(req.user.role)) {
      throw new ForbiddenException('Accès refusé pour ce rôle');
    }
    return true;
  }
}
