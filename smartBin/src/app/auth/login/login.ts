import { Component, inject, signal } from '@angular/core';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { Router, RouterLink } from '@angular/router';
import { AuthService } from '../services/auth.service';
import { ROLE_HOME } from '../models/role';
import { emailCom } from '../validators/auth.validators';

@Component({
  selector: 'app-login',
  imports: [ReactiveFormsModule, RouterLink],
  templateUrl: './login.html',
  styleUrl: '../styles/auth-page.css',
})
export class Login {
  private auth = inject(AuthService);
  private router = inject(Router);

  readonly form = inject(FormBuilder).nonNullable.group({
    email: ['', [Validators.required, emailCom]],
    password: ['', Validators.required],
  });

  submitted = false;

  /** Erreur renvoyée lorsque l'email ne correspond à aucun compte. */
  readonly loginError = signal<string | null>(null);

  /** État d'affichage du mot de passe (UI uniquement). */
  readonly showPassword = signal(false);

  togglePassword(): void {
    this.showPassword.update(v => !v);
  }

  hasError(field: 'email' | 'password'): boolean {
    const control = this.form.controls[field];
    // Les erreurs ne s'affichent qu'après un clic sur « Se connecter »
    return this.submitted && control.invalid;
  }

  submit(): void {
    this.submitted = true;
    this.loginError.set(null);
    if (this.form.invalid) return;

    const { email, password } = this.form.getRawValue();
    const user = this.auth.login(email, password);
    if (!user) {
      this.loginError.set('Aucun compte n\'est associé à cet email.');
      return;
    }
    this.router.navigateByUrl(ROLE_HOME[user.role]);
  }
}
