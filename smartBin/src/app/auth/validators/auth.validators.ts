import { AbstractControl, ValidationErrors, ValidatorFn, Validators } from '@angular/forms';

/** Email au format  xxxx@xxxx.com  (sans espace, un seul @, se terminant par .com). */
export const EMAIL_COM_PATTERN = /^[^\s@]+@[^\s@.]+(\.[^\s@.]+)*\.com$/i;

export const emailCom: ValidatorFn = Validators.pattern(EMAIL_COM_PATTERN);

/** Vérifie que les champs `password` et `confirmPassword` d'un groupe sont identiques. */
export const passwordsMatch: ValidatorFn = (group: AbstractControl): ValidationErrors | null => {
  const password = group.get('password')?.value;
  const confirm = group.get('confirmPassword')?.value;
  return password && confirm && password !== confirm ? { passwordsMismatch: true } : null;
};
