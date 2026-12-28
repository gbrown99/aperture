import { Component } from '@angular/core';
import { RouterLink } from '@angular/router';
import { AuthLayout } from '../../sub-components/auth-layout/auth-layout';

@Component({
  selector: 'app-not-found',
  imports: [AuthLayout, RouterLink],
  template: `
    <app-auth-layout heading="Page not found">
      <p>There's nothing at this address. The link may be old, or missing a piece.</p>
      <a class="action-btn" routerLink="/courses">Go to your courses</a>
    </app-auth-layout>
  `,
  styles: `
    a {
      width: fit-content;
      text-decoration: none;
    }
  `,
})
export class NotFound {}
