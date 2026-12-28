import { Component, input } from '@angular/core';
import { SiteIdentity } from '../site-identity/site-identity';

/** The frame around every page people see before signing in. The form goes inside it. */
@Component({
  selector: 'app-auth-layout',
  imports: [SiteIdentity],
  templateUrl: './auth-layout.html',
  styleUrl: './auth-layout.css',
})
export class AuthLayout {
  heading = input.required<string>();
}
