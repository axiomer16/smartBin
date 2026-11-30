import { Component, inject, signal } from '@angular/core';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { Router, RouterLink } from '@angular/router';
import { AuthService } from '../services/auth.service';
import { ROLE_HOME } from '../models/role';
import { emailCom, passwordsMatch } from '../validators/auth.validators';

type Field = 'nom' | 'prenom' | 'email' | 'password' | 'confirmPassword';

/** Inscription réservée aux citoyens. */
@Component({
  selector: 'app-register',
  imports: [ReactiveFormsModule, RouterLink],
  templateUrl: './register.html',
  styleUrl: '../styles/auth-page.css',
})
export class Register {
  private auth = inject(AuthService);
  private router = inject(Router);

  readonly form = inject(FormBuilder).nonNullable.group(
    {
      nom: ['', [Validators.required, Validators.pattern(/\S/)]],
      prenom: ['', [Validators.required, Validators.pattern(/\S/)]],
      email: ['', [Validators.required, emailCom]],
      password: ['', [Validators.required, Validators.minLength(6)]],
      confirmPassword: ['', Validators.required],
    },
    { validators: passwordsMatch },
  );

  submitted = false;

  readonly registerError = signal<string | null>(null);
  readonly loading = signal(false);
  readonly showPassword = signal(false);

  togglePassword(): void {
    this.showPassword.update(v => !v);
  }

  /** Les erreurs ne s'affichent qu'après un clic sur « Créer mon compte ». */
  hasError(field: Field): boolean {
    if (!this.submitted) return false;
    if (field === 'confirmPassword' && this.form.hasError('passwordsMismatch')) return true;
    return this.form.controls[field].invalid;
  }

  async submit(): Promise<void> {
    this.submitted = true;
    this.registerError.set(null);
    if (this.form.invalid || this.loading()) return;

    const { email, nom, prenom, password } = this.form.getRawValue();
    this.loading.set(true);
    try {
      const user = await this.auth.register(email, nom, prenom, password);
      await this.router.navigateByUrl(ROLE_HOME[user.role]);
    } catch (err) {
      this.registerError.set((err as Error).message);
    } finally {
      this.loading.set(false);
    }
  }
}
