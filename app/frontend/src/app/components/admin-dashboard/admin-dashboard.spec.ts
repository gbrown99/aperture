import { ComponentFixture, TestBed } from '@angular/core/testing';
import { signal } from '@angular/core';
import { vi } from 'vitest';
import { Chart } from 'chart.js';
import { AdminDashboard } from './admin-dashboard';
import { AcademicTermService } from '../../services/academic-term.service';
import { of, throwError } from 'rxjs';
import { AdminService } from '../../services/admin.service';
import { AdminUser } from '../../models/admin.model';
import { SiteBrandingService } from '../../services/site-branding.service';
import {
  DEFAULT_SITE_BRANDING,
  MAX_SITE_LOGO_BYTES,
  SiteBranding,
} from '../../models/site-branding.model';

vi.mock('chart.js', () => {
  class Chart {
    static defaults = { font: { family: '' } };
    static register = vi.fn();
    static instances: Chart[] = [];

    type: string;
    data: { labels: string[]; datasets: Array<{ data: number[] }> };
    update = vi.fn();
    destroy = vi.fn();

    constructor(
      _canvas: HTMLCanvasElement,
      config: { type: string; data: { labels: string[]; datasets: Array<{ data: number[] }> } }
    ) {
      this.type = config.type;
      this.data = config.data;
      Chart.instances.push(this);
    }
  }

  return { Chart, registerables: [] };
});

type MockChart = {
  type: string;
  data: { labels: string[]; datasets: Array<{ data: number[] }> };
  update: ReturnType<typeof vi.fn>;
  destroy: ReturnType<typeof vi.fn>;
};

function getMockCharts(): MockChart[] {
  return (Chart as unknown as { instances: MockChart[] }).instances;
}

describe('AdminDashboard', () => {
  let component: AdminDashboard;
  let fixture: ComponentFixture<AdminDashboard>;
  let deleteUser: ReturnType<typeof vi.fn>;
  let branding: ReturnType<typeof signal<SiteBranding>>;
  let siteBrandingService: {
    branding: typeof branding;
    uploadLogo: ReturnType<typeof vi.fn>;
    resetLogo: ReturnType<typeof vi.fn>;
  };

  beforeEach(async () => {
    getMockCharts().length = 0;
    vi.clearAllMocks();
    deleteUser = vi.fn(() => of(undefined));
    branding = signal({ ...DEFAULT_SITE_BRANDING });
    siteBrandingService = {
      branding,
      uploadLogo: vi.fn(() => {
        const updated = {
          ...DEFAULT_SITE_BRANDING,
          logo_url: '/api/site-branding/logo?v=1',
          is_custom_logo: true,
        };
        branding.set(updated);
        return of(updated);
      }),
      resetLogo: vi.fn(() => {
        branding.set({ ...DEFAULT_SITE_BRANDING });
        return of(branding());
      }),
    };

    await TestBed.configureTestingModule({
      imports: [AdminDashboard],
      providers: [
        {
          provide: AcademicTermService,
          useValue: {
            listTerms: vi.fn(() => of([])),
            createTerm: vi.fn(),
            updateTerm: vi.fn(),
            deleteTerm: vi.fn(),
          },
        },
        { provide: SiteBrandingService, useValue: siteBrandingService },
        {
          provide: AdminService,
          useValue: {
            getSummary: () => of({
              total_users: 12, active_users: 12, disabled_users: 0,
              admins: 1, professors: 2, students: 9, signed_in_users: 1,
            }),
            getActivity: () => of({
              sign_ins: [
                { day: '2026-10-02', count: 4 },
                { day: '2026-10-03', count: 0 },
                { day: '2026-10-04', count: 1 },
              ],
              signed_in: [{
                user_id: 'u1', name: 'Alice Chen', email: 'alice@example.com',
                last_active_at: '2026-10-04T09:00:00',
              }],
            }),
            listUsers: () => of({ items: [], total: 0, limit: 25, offset: 0 }),
            deleteUser,
          },
        },
      ],
    }).compileComponents();

    fixture = TestBed.createComponent(AdminDashboard);
    component = fixture.componentInstance;
    fixture.detectChanges();
    await fixture.whenStable();
  });

  it('should create', () => {
    expect(component).toBeTruthy();
  });

  it('renders preset-term management', () => {
    const manager = fixture.nativeElement.querySelector('app-academic-term-manager');
    expect(manager).not.toBeNull();
    expect(manager.textContent).toContain('Preset academic terms');
  });

  it('renders site-wide logo management', () => {
    const card = fixture.nativeElement.querySelector('.site-branding-card');
    expect(card.textContent).toContain('Site logo');
    expect(card.textContent).toContain('every user');
    expect(card.querySelector('.site-logo-preview img').getAttribute('src')).toBe('/ApertureLogoFull.svg');
  });

  it('rejects unsupported and oversized logo files before upload', () => {
    const unsupportedInput = { files: [new File(['text'], 'logo.svg', { type: 'image/svg+xml' })], value: 'logo.svg' };
    component.onLogoFileSelected({ target: unsupportedInput } as unknown as Event);
    expect(component.logoError).toContain('PNG, JPEG, or WebP');

    const oversizedInput = {
      files: [new File([new Uint8Array(MAX_SITE_LOGO_BYTES + 1)], 'large.png', { type: 'image/png' })],
      value: 'large.png',
    };
    component.onLogoFileSelected({ target: oversizedInput } as unknown as Event);
    expect(component.logoError).toContain('2 MB or smaller');

    component.uploadSiteLogo();
    expect(siteBrandingService.uploadLogo).not.toHaveBeenCalled();
  });

  it('uploads a selected logo without tying it to an institution', () => {
    const file = new File([new Uint8Array([0x89, 0x50, 0x4e, 0x47])], 'logo.png', { type: 'image/png' });
    component.onLogoFileSelected({ target: { files: [file], value: 'logo.png' } } as unknown as Event);
    component.uploadSiteLogo();

    expect(siteBrandingService.uploadLogo).toHaveBeenCalledWith(file);
    expect(component.logoNotice).toBe('Logo updated');
    expect(component.selectedLogoFile).toBeNull();
  });

  it('restores the default site logo', () => {
    component.resetSiteLogo();

    expect(siteBrandingService.resetLogo).toHaveBeenCalledTimes(1);
    expect(component.logoNotice).toBe('Default restored');
  });

  it('should initialize line, bar, and doughnut charts on first render', () => {
    expect(getMockCharts().map(chart => chart.type)).toEqual(['line', 'bar', 'doughnut']);
  });

  it('charts the sign-ins for each day and lists who is signed in', () => {
    const [signIns, roles, signedIn] = getMockCharts();

    expect(signIns.data.labels).toEqual(['Fri', 'Sat', 'Sun']);
    expect(signIns.data.datasets[0].data).toEqual([4, 0, 1]);
    expect(roles.data.datasets[0].data).toEqual([1, 2, 9]);
    expect(signedIn.data.datasets[0].data).toEqual([1, 11]);
    expect(fixture.nativeElement.textContent).toContain('5 in the past 7 days');
    expect(fixture.nativeElement.querySelector('app-admin-sessions-table').textContent).toContain('Alice Chen');
  });

  it('should destroy all chart instances on component teardown', () => {
    fixture.destroy();

    getMockCharts().forEach(chart => {
      expect(chart.destroy).toHaveBeenCalledTimes(1);
    });
  });

  it('ignores a save on another row while a user mutation is already in flight', () => {
    // A different row is mid-request; saving here must not proceed (and thus
    // not reassign busyUserId, which would desync the busy row's controls).
    component.busyUserId = 'busy-user';

    component.onSaveUser({
      userId: 'other-user',
      firstName: 'New',
      lastName: 'Name',
      email: 'other@example.com',
      role: 'Student',
      status: 'active',
      studentNumber: null,
    });

    expect(component.busyUserId).toBe('busy-user');
  });

  it('keeps the user table on screen when a delete is refused', () => {
    deleteUser.mockReturnValue(throwError(() => new Error('refused')));

    component.onDeleteUser({ id: 'u1', fullName: 'Alice Chen' } as AdminUser);
    fixture.detectChanges();

    const page: HTMLElement = fixture.nativeElement;
    expect(page.querySelector('.error-toast')?.textContent).toContain('cannot be deleted');
    expect(page.querySelector('app-admin-user-table')).not.toBeNull();
  });

  it('does not leave a success message covering a later error', () => {
    component.users = [
      new AdminUser('u1', 'Alice', 'Chen', 'alice.chen@example.com', 'Student', 'active', '2026-01-05T09:00:00Z', false),
    ];
    component.userNotice = 'Changes saved for Alice Chen.';

    component.onSaveUser({
      userId: 'u1',
      firstName: '',
      lastName: 'Chen',
      email: 'alice.chen@example.com',
      role: 'Student',
      status: 'active',
      studentNumber: null,
    });

    expect(component.userActionError).toContain('are required');
    expect(component.userNotice).toBe('');
  });
});
