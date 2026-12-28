import { ComponentFixture, TestBed } from '@angular/core/testing';
import { AdminSessionsTable } from './admin-sessions-table';
import { SignedInUser } from '../../models/admin.model';

describe('AdminSessionsTable', () => {
  let fixture: ComponentFixture<AdminSessionsTable>;

  const users: SignedInUser[] = [
    { user_id: '1', name: 'Alice Johnson', email: 'alice@example.com', last_active_at: '2026-10-05T14:30:00' },
    { user_id: '2', name: 'Bob Smith', email: 'bob@example.com', last_active_at: '2026-10-05T09:05:00' },
  ];

  const render = (rows: SignedInUser[], total = rows.length): HTMLElement => {
    fixture = TestBed.createComponent(AdminSessionsTable);
    fixture.componentRef.setInput('users', rows);
    fixture.componentRef.setInput('total', total);
    fixture.detectChanges();
    return fixture.nativeElement;
  };

  it('shows each person and when they were last active', () => {
    const rows = render(users).querySelectorAll('.session-row');

    expect(rows.length).toBe(2);
    expect(rows[0].textContent).toContain('Alice Johnson');
    expect(rows[0].textContent).toContain('Last active Oct 5, 2:30 PM');
  });

  it('says how many people are not listed', () => {
    expect(render(users, 2).textContent).not.toContain('more');
    expect(render(users, 9).textContent).toContain('and 7 more');
  });

  it('asks to sign out the person in that row', () => {
    const buttons = render(users).querySelectorAll('button');
    const emitted: string[] = [];
    fixture.componentInstance.forceLogout.subscribe((id: string) => emitted.push(id));

    buttons[1].click();

    expect(emitted).toEqual(['2']);
  });

  it('says so when nobody is signed in', () => {
    expect(render([]).textContent).toContain('Nobody is signed in');
  });
});
