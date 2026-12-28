import { Routes } from '@angular/router';

import { Login } from './components/login/login';
import { authGuard } from './guards/auth.guard';
import { guestGuard } from './guards/guest.guard';
import { roleGuard } from './guards/role.guard';

const title = (page: string) => `${page} | Aperture`;

// Only the sign-in page is in the first download. The others load when they're opened.
export const routes: Routes = [
  { path: '', redirectTo: 'login', pathMatch: 'full' },
  { path: 'dashboard', redirectTo: 'courses' },
  { path: 'login', title: title('Sign in'), component: Login, canActivate: [guestGuard] },
  {
    path: 'registration',
    title: title('Create account'),
    loadComponent: () => import('./components/registration/registration').then((m) => m.Registration),
  },
  {
    path: 'forgot-password',
    title: title('Forgot password'),
    loadComponent: () =>
      import('./components/forgot-password/forgot-password').then((m) => m.ForgotPassword),
  },
  {
    path: 'reset-password',
    title: title('Reset password'),
    loadComponent: () =>
      import('./components/reset-password/reset-password').then((m) => m.ResetPassword),
  },
  {
    path: 'admin',
    title: title('Admin'),
    loadComponent: () =>
      import('./components/admin-dashboard/admin-dashboard').then((m) => m.AdminDashboard),
    canActivate: [authGuard, roleGuard(['admin'])],
  },
  {
    path: 'courses',
    title: title('Courses'),
    loadComponent: () => import('./components/courses/courses').then((m) => m.Courses),
    canActivate: [authGuard],
  },
  {
    path: 'courses/:id',
    title: title('Course'),
    loadComponent: () =>
      import('./components/course-detail/course-detail').then((m) => m.CourseDetail),
    canActivate: [authGuard],
  },
  {
    path: 'grades/:gradeId/annotations',
    title: title('Exam results'),
    loadComponent: () =>
      import('./components/annotated-exam-view/annotated-exam-view').then((m) => m.AnnotatedExamView),
    canActivate: [authGuard, roleGuard(['professor', 'admin'])],
  },
  {
    path: 'grades/:gradeId/results',
    title: title('Your results'),
    loadComponent: () =>
      import('./components/student-exam-view/student-exam-view').then((m) => m.StudentExamView),
    canActivate: [authGuard, roleGuard(['student'])],
  },
  {
    path: 'canvas/results',
    title: title('Your results'),
    loadComponent: () =>
      import('./components/canvas-student-exam-view/canvas-student-exam-view').then(
        (m) => m.CanvasStudentExamView,
      ),
  },
  {
    path: 'regrade',
    title: title('Re-grade requests'),
    loadComponent: () =>
      import('./components/regrade-requests/regrade-requests').then((m) => m.RegradeRequests),
    canActivate: [authGuard],
  },
  {
    path: 'notifications',
    title: title('Notifications'),
    loadComponent: () =>
      import('./components/notifications/notifications').then((m) => m.Notifications),
    canActivate: [authGuard],
  },
  {
    path: 'account',
    title: title('Account'),
    loadComponent: () => import('./components/account/account').then((m) => m.Account),
    canActivate: [authGuard],
  },
  {
    path: 'join/:inviteLink',
    title: title('Join a course'),
    loadComponent: () => import('./components/join-course/join-course').then((m) => m.JoinCourse),
    canActivate: [authGuard],
  },
  {
    path: '**',
    title: title('Page not found'),
    loadComponent: () => import('./components/not-found/not-found').then((m) => m.NotFound),
  },
];
