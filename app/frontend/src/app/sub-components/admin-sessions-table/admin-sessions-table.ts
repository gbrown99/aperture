import { DatePipe } from '@angular/common';
import { Component, EventEmitter, Input, Output } from '@angular/core';
import { SignedInUser } from '../../models/admin.model';

@Component({
  selector: 'app-admin-sessions-table',
  imports: [DatePipe],
  templateUrl: './admin-sessions-table.html',
  styleUrl: './admin-sessions-table.css',
})
export class AdminSessionsTable {
  @Input() users: SignedInUser[] = [];
  @Input() total = 0;
  @Output() forceLogout = new EventEmitter<string>();
}
