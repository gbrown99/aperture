import { Component, signal } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { of } from 'rxjs';

import { AuthLayout } from './auth-layout';
import { DEFAULT_SITE_BRANDING } from '../../models/site-branding.model';
import { SiteBrandingService } from '../../services/site-branding.service';

@Component({
  imports: [AuthLayout],
  template: '<app-auth-layout heading="Welcome back"><form>The form</form></app-auth-layout>',
})
class Page {}

describe('AuthLayout', () => {
  it('shows the heading above the form it wraps', () => {
    const branding = signal({ ...DEFAULT_SITE_BRANDING });
    TestBed.configureTestingModule({
      providers: [
        { provide: SiteBrandingService, useValue: { branding, ensureLoaded: () => of(branding()) } },
      ],
    });
    const fixture = TestBed.createComponent(Page);
    fixture.detectChanges();

    const title = fixture.nativeElement.querySelector('#formTitle');
    expect(title.textContent).toBe('Welcome back');
    expect(title.nextElementSibling.textContent).toBe('The form');
  });
});
