import { signal } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { Title } from '@angular/platform-browser';
import { provideRouter } from '@angular/router';
import { RouterTestingHarness } from '@angular/router/testing';
import { of } from 'rxjs';

import { routes } from './app.routes';
import { DEFAULT_SITE_BRANDING } from './models/site-branding.model';
import { SiteBrandingService } from './services/site-branding.service';

describe('routes', () => {
  beforeEach(() => {
    const branding = signal({ ...DEFAULT_SITE_BRANDING });
    TestBed.configureTestingModule({
      providers: [
        provideRouter(routes),
        { provide: SiteBrandingService, useValue: { branding, ensureLoaded: () => of(branding()) } },
      ],
    });
  });

  it('shows a page for addresses that do not exist', async () => {
    const harness = await RouterTestingHarness.create('/no/such/page');

    expect(harness.routeNativeElement?.textContent).toContain('Page not found');
    expect(harness.routeNativeElement?.querySelector('a')?.getAttribute('href')).toBe('/courses');
    expect(TestBed.inject(Title).getTitle()).toBe('Page not found | Aperture');
  });

  it('gives every page a title', () => {
    const untitled = routes.filter((route) => route.redirectTo === undefined && !route.title);

    expect(untitled).toEqual([]);
  });
});
