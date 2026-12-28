import { TestBed } from '@angular/core/testing';
import { ThemeService } from './theme.service';

describe('ThemeService', () => {
  let service: ThemeService;

  beforeEach(() => {
    localStorage.removeItem('theme:activeScheme');
    document.body.classList.remove('dark-mode', 'scheme-classic');

    TestBed.configureTestingModule({});
    service = TestBed.inject(ThemeService);
  });

  afterEach(() => {
    localStorage.removeItem('theme:activeScheme');
    document.body.classList.remove('dark-mode', 'scheme-classic');
  });

  it('should use the default scheme when nothing is stored', () => {
    expect(service.activeSchemeId()).toBe('default');
    // The default palette lives in :root, so it adds no scheme-* class.
    expect(document.body.className).not.toContain('scheme-');
  });

  it('should fall back to the default scheme when the stored id is unrecognized', () => {
    localStorage.setItem('theme:activeScheme', 'not-a-real-scheme');
    TestBed.resetTestingModule();
    TestBed.configureTestingModule({});
    const fresh = TestBed.inject(ThemeService);
    expect(fresh.activeSchemeId()).toBe('default');
  });

  it('should apply the dark-mode body class when selecting the dark scheme', () => {
    service.selectScheme('dark');
    expect(service.activeSchemeId()).toBe('dark');
    expect(document.body.classList.contains('dark-mode')).toBe(true);
    expect(localStorage.getItem('theme:activeScheme')).toBe('dark');
  });

  it('should remove the dark-mode body class and apply scheme-classic when switching back to classic', () => {
    service.selectScheme('dark');
    service.selectScheme('classic');
    expect(document.body.classList.contains('dark-mode')).toBe(false);
    expect(document.body.classList.contains('scheme-classic')).toBe(true);
  });

  it('should apply the scheme-ocean body class when selecting the ocean scheme', () => {
    service.selectScheme('ocean');
    expect(service.activeSchemeId()).toBe('ocean');
    expect(document.body.classList.contains('scheme-ocean')).toBe(true);
  });

  it('should apply the scheme-amethyst body class when selecting the amethyst scheme', () => {
    service.selectScheme('amethyst');
    expect(service.activeSchemeId()).toBe('amethyst');
    expect(document.body.classList.contains('scheme-amethyst')).toBe(true);
  });

  it('should reject selecting an unknown scheme id', () => {
    service.selectScheme('not-a-real-scheme');
    expect(service.activeSchemeId()).toBe('default');
  });
});
