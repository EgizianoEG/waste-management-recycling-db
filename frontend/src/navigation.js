import {
  BarChart3,
  CalendarDays,
  ClipboardList,
  FileText,
  Home,
  KeyRound,
  Recycle,
  Route,
  ScrollText,
  Truck,
  UserRound,
} from 'lucide-react';

const pages = {
  overview: { label: 'Overview', path: '/overview', icon: Home },
  bins: { label: 'Smart bins', path: '/bins', icon: ClipboardList },
  fleet: { label: 'Fleet', path: '/trucks', icon: Truck },
  routes: { label: 'Routes', path: '/routes', icon: Route },
  trips: { label: 'Trips', path: '/trips', icon: CalendarDays },
  requests: { label: 'Service requests', path: '/requests', icon: FileText },
  recycling: { label: 'Recycling', path: '/recycling', icon: Recycle },
  reference: { label: 'Reference data', path: '/reference', icon: ScrollText },
  reports: { label: 'Reports', path: '/reports', icon: BarChart3 },
  audit: { label: 'Audit trail', path: '/audit', icon: ScrollText },
  stops: { label: 'Assigned stops', path: '/my-stops', icon: Route },
  schedules: { label: 'Collection schedules', path: '/schedules', icon: CalendarDays },
  myRequests: { label: 'My requests', path: '/my-requests', icon: FileText },
  newRequest: { label: 'New request', path: '/new-request', icon: FileText },
  otp: { label: 'OTP verification', path: '/otp', icon: KeyRound },
};

export const ROLE_NAMES = {
  APP_ADMIN: 'System administrator',
  APP_DISPATCHER: 'Dispatcher',
  APP_DRIVER: 'Driver',
  APP_INSPECTOR: 'Facility inspector',
  APP_ANALYST: 'Environmental analyst',
  APP_CITIZEN: 'Citizen',
};

export const ROLE_HOME = {
  APP_ADMIN: '/overview',
  APP_DISPATCHER: '/overview',
  APP_DRIVER: '/my-stops',
  APP_INSPECTOR: '/recycling',
  APP_ANALYST: '/overview',
  APP_CITIZEN: '/my-requests',
};

export const ROLE_NAV = {
  APP_ADMIN: ['overview', 'bins', 'fleet', 'routes', 'trips', 'requests', 'recycling', 'reference', 'reports', 'audit'],
  APP_DISPATCHER: ['overview', 'bins', 'fleet', 'routes', 'trips', 'requests', 'schedules'],
  APP_DRIVER: ['stops', 'trips'],
  APP_INSPECTOR: ['recycling'],
  APP_ANALYST: ['overview', 'reports', 'bins'],
  APP_CITIZEN: ['schedules', 'myRequests', 'newRequest', 'otp'],
};

export function getNavItems(role) {
  return (ROLE_NAV[role] || []).map((key) => pages[key]);
}
