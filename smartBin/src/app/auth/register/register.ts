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
      password: ['', Validators.required],
      confirmPassword: ['', Validators.required],
    },
    { validators: passwordsMatch },
  );

  submitted = false;

  readonly registerError = signal<string | null>(null);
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

  submit(): void {
    this.submitted = true;
    this.registerError.set(null);
    if (this.form.invalid) return;

    const { email, nom, prenom, password } = this.form.getRawValue();
    const user = this.auth.register(email, nom, prenom, password);
    if (!user) {
      this.registerError.set('Un compte existe déjà avec cet email.');
      return;
    }
    this.router.navigateByUrl(ROLE_HOME[user.role]);
  }
}
