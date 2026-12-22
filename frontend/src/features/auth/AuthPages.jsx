import { useState } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { Link, Navigate, useNavigate } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { get, post } from '../../api/client.js';
import { useAuth } from './AuthProvider.jsx';
import { ROLE_HOME } from '../../navigation.js';
import { ErrorState, LoadingState } from '../../components/States.jsx';
import DataTable from '../../components/DataTable.jsx';

const loginSchema = z.object({
  username: z.string().min(1, 'Enter your username.'),
  password: z.string().min(1, 'Enter your password.'),
});

const registerSchema = z.object({
  username: z.string().min(3, 'Username must have at least 3 characters.').max(50),
  email: z.string().email('Enter a valid email address.').max(100),
  password: z.string().min(8, 'Password must have at least 8 characters.').max(128),
  first_name: z.string().trim().min(1, 'Enter your first name.').max(50),
  last_name: z.string().trim().min(1, 'Enter your last name.').max(50),
  zone_id: z.coerce.number().int().positive('Choose your zone.'),
  phone: z.string().max(20).optional(),
  street: z.string().max(150).optional(),
  city: z.string().max(50).optional(),
});

const otpRequestSchema = z.object({
  identifier: z.string().min(1, 'Enter your username or email.').max(100),
  purpose: z.enum(['LOGIN', 'PASSWORD_RESET', 'REGISTRATION']),
});

const otpVerifySchema = z.object({
  identifier: z.string().min(1, 'Enter your username or email.').max(100),
  purpose: z.enum(['LOGIN', 'PASSWORD_RESET', 'REGISTRATION']),
  code: z.string().regex(/^\d{6}$/, 'Enter the six-digit code.'),
});

function AuthLayout({ title, children }) {
  return (
    <main className="auth-page">
      <header className="auth-header">
        <Link className="brand" to="/schedules">
          <span className="brand-mark" aria-hidden="true">♻</span>
          <span>Waste Management</span>
        </Link>
        <Link className="text-link" to="/schedules">Public collection schedules</Link>
      </header>
      <section className="auth-card panel" aria-labelledby="auth-title">
        <p className="eyebrow">Waste Management & Recycling</p>
        <h1 id="auth-title">{title}</h1>
        {children}
      </section>
    </main>
  );
}

function FormError({ error }) {
  if (!error) return null;
  return <p className="form-error" role="alert">{error.message || 'Please check your information and try again.'}</p>;
}

function FieldError({ error, id }) {
  return error ? <p className="field-error" id={`${id}-error`}>{error.message}</p> : null;
}

export function LoginPage() {
  const { signIn, user } = useAuth();
  const navigate = useNavigate();
  const [serverError, setServerError] = useState(null);
  const { register, handleSubmit, formState: { errors, isSubmitting } } = useForm({
    resolver: zodResolver(loginSchema),
  });

  if (user) return <NavigateHome />;

  async function submit(values) {
    setServerError(null);
    try {
      const profile = await signIn(values);
      navigate(ROLE_HOME[profile.role_code] || '/overview', { replace: true });
    } catch (error) {
      setServerError(error);
    }
  }

  return (
    <AuthLayout title="Sign in">
      <form className="stack-form" method="post" onSubmit={handleSubmit(submit)}>
        <div className="field">
          <label htmlFor="login-username">Username</label>
          <input id="login-username" autoComplete="username" autoCapitalize="none" spellCheck="false" required {...register('username')} aria-invalid={Boolean(errors.username)} aria-describedby={errors.username ? 'login-username-error' : undefined} />
          <FieldError id="login-username" error={errors.username} />
        </div>
        <div className="field">
          <label htmlFor="login-password">Password</label>
          <input id="login-password" type="password" autoComplete="current-password" required {...register('password')} aria-invalid={Boolean(errors.password)} aria-describedby={errors.password ? 'login-password-error' : undefined} />
          <FieldError id="login-password" error={errors.password} />
        </div>
        <FormError error={serverError} />
        <button className="button button-primary button-wide" type="submit" disabled={isSubmitting}>
          {isSubmitting ? 'Signing in…' : 'Sign in'}
        </button>
      </form>
      <div className="auth-links">
        <Link to="/register">Create a citizen account</Link>
        <Link to="/otp">Verify an OTP</Link>
      </div>
    </AuthLayout>
  );
}

function NavigateHome() {
  const { user } = useAuth();
  return <Navigate to={ROLE_HOME[user.role_code] || '/overview'} replace />;
}

export function RegisterPage() {
  const { registerCitizen, user } = useAuth();
  const navigate = useNavigate();
  const [serverError, setServerError] = useState(null);
  const zones = useQuery({ queryKey: ['public-zones'], queryFn: () => get('/zones') });
  const { register, handleSubmit, formState: { errors, isSubmitting } } = useForm({
    resolver: zodResolver(registerSchema),
  });

  if (user) return <NavigateHome />;

  async function submit(values) {
    setServerError(null);
    try {
      const profile = await registerCitizen({
        ...values,
        phone: values.phone || null,
        street: values.street || null,
        city: values.city || null,
      });
      navigate(ROLE_HOME[profile.role_code] || '/my-requests', { replace: true });
    } catch (error) {
      setServerError(error);
    }
  }

  return (
    <AuthLayout title="Create a citizen account">
      {zones.isLoading ? <LoadingState label="Loading service zones…" /> : zones.isError ? (
        <ErrorState error={zones.error} onRetry={() => zones.refetch()} />
      ) : (
        <form className="stack-form" method="post" onSubmit={handleSubmit(submit)}>
          <div className="form-grid">
            <div className="field"><label htmlFor="register-username">Username</label><input id="register-username" autoComplete="username" required {...register('username')} aria-invalid={Boolean(errors.username)} aria-describedby={errors.username ? 'register-username-error' : undefined} />{errors.username && <FieldError id="register-username" error={errors.username} />}</div>
            <div className="field"><label htmlFor="register-email">Email</label><input id="register-email" type="email" autoComplete="email" required {...register('email')} aria-invalid={Boolean(errors.email)} aria-describedby={errors.email ? 'register-email-error' : undefined} />{errors.email && <FieldError id="register-email" error={errors.email} />}</div>
            <div className="field"><label htmlFor="register-first-name">First name</label><input id="register-first-name" autoComplete="given-name" required {...register('first_name')} aria-invalid={Boolean(errors.first_name)} aria-describedby={errors.first_name ? 'register-first-name-error' : undefined} />{errors.first_name && <FieldError id="register-first-name" error={errors.first_name} />}</div>
            <div className="field"><label htmlFor="register-last-name">Last name</label><input id="register-last-name" autoComplete="family-name" required {...register('last_name')} aria-invalid={Boolean(errors.last_name)} aria-describedby={errors.last_name ? 'register-last-name-error' : undefined} />{errors.last_name && <FieldError id="register-last-name" error={errors.last_name} />}</div>
          </div>
          <div className="field"><label htmlFor="register-password">Password</label><p className="field-hint" id="register-password-hint">Use at least 8 characters.</p><input id="register-password" type="password" autoComplete="new-password" minLength={8} required {...register('password')} aria-describedby={`register-password-hint${errors.password ? ' register-password-error' : ''}`} aria-invalid={Boolean(errors.password)} />{errors.password && <FieldError id="register-password" error={errors.password} />}</div>
          <div className="field"><label htmlFor="register-zone">Service zone</label><select id="register-zone" required {...register('zone_id')} defaultValue="" aria-invalid={Boolean(errors.zone_id)} aria-describedby={errors.zone_id ? 'register-zone-error' : undefined}><option value="" disabled>Choose your zone</option>{(zones.data?.items || []).map((zone) => <option key={zone.zone_id} value={zone.zone_id}>{zone.name} ({zone.code})</option>)}</select>{errors.zone_id && <FieldError id="register-zone" error={errors.zone_id} />}</div>
          <div className="form-grid">
            <div className="field"><label htmlFor="register-phone">Phone <span className="optional-label">(optional)</span></label><input id="register-phone" type="tel" autoComplete="tel" {...register('phone')} /></div>
            <div className="field"><label htmlFor="register-street">Street <span className="optional-label">(optional)</span></label><input id="register-street" autoComplete="address-line1" {...register('street')} /></div>
          </div>
          <div className="field"><label htmlFor="register-city">City <span className="optional-label">(optional)</span></label><input id="register-city" autoComplete="address-level2" {...register('city')} /></div>
          <FormError error={serverError} />
          <button className="button button-primary button-wide" type="submit" disabled={isSubmitting}>{isSubmitting ? 'Creating account…' : 'Create account'}</button>
        </form>
      )}
      <div className="auth-links"><Link to="/login">Already have an account? Sign in</Link></div>
    </AuthLayout>
  );
}

export function OtpPage() {
  const [requestResult, setRequestResult] = useState(null);
  const [requestError, setRequestError] = useState(null);
  const [verifyResult, setVerifyResult] = useState(null);
  const [verifyError, setVerifyError] = useState(null);
  const requestForm = useForm({ resolver: zodResolver(otpRequestSchema), defaultValues: { purpose: 'LOGIN' } });
  const verifyForm = useForm({ resolver: zodResolver(otpVerifySchema), defaultValues: { purpose: 'LOGIN' } });

  async function requestCode(values) {
    setRequestError(null);
    setRequestResult(null);
    try {
      setRequestResult(await post('/auth/otp/request', values));
    } catch (error) {
      setRequestError(error);
    }
  }

  async function verifyCode(values) {
    setVerifyError(null);
    setVerifyResult(null);
    try {
      setVerifyResult(await post('/auth/otp/verify', values));
    } catch (error) {
      setVerifyError(error);
    }
  }

  return (
    <AuthLayout title="OTP verification">
      <p className="page-intro">OTP verification is a standalone security flow and does not replace sign-in.</p>
      <form className="stack-form" method="post" onSubmit={requestForm.handleSubmit(requestCode)}>
        <h2>Request a code</h2>
        <div className="field"><label htmlFor="otp-identifier">Username or email</label><input id="otp-identifier" autoComplete="username" required {...requestForm.register('identifier')} aria-invalid={Boolean(requestForm.formState.errors.identifier)} aria-describedby={requestForm.formState.errors.identifier ? 'otp-identifier-error' : undefined} />{requestForm.formState.errors.identifier && <FieldError id="otp-identifier" error={requestForm.formState.errors.identifier} />}</div>
        <div className="field"><label htmlFor="otp-purpose">Purpose</label><select id="otp-purpose" {...requestForm.register('purpose')}><option value="LOGIN">Login</option><option value="PASSWORD_RESET">Password reset</option><option value="REGISTRATION">Registration</option></select></div>
        <FormError error={requestError} />
        <button className="button button-secondary" type="submit" disabled={requestForm.formState.isSubmitting}>{requestForm.formState.isSubmitting ? 'Requesting…' : 'Request OTP'}</button>
        {requestResult && <div className="notice" role="status"><strong>{requestResult.message}</strong><p>Expires {new Date(requestResult.expires_at).toLocaleString()}.</p>{requestResult.demo_otp && <p className="dev-code"><span>Development demo code:</span> <code>{requestResult.demo_otp}</code></p>}</div>}
      </form>
      <hr className="section-divider" />
      <form className="stack-form" method="post" onSubmit={verifyForm.handleSubmit(verifyCode)}>
        <h2>Verify a code</h2>
        <div className="field"><label htmlFor="verify-identifier">Username or email</label><input id="verify-identifier" autoComplete="username" required {...verifyForm.register('identifier')} aria-invalid={Boolean(verifyForm.formState.errors.identifier)} aria-describedby={verifyForm.formState.errors.identifier ? 'verify-identifier-error' : undefined} />{verifyForm.formState.errors.identifier && <FieldError id="verify-identifier" error={verifyForm.formState.errors.identifier} />}</div>
        <div className="field"><label htmlFor="verify-purpose">Purpose</label><select id="verify-purpose" {...verifyForm.register('purpose')}><option value="LOGIN">Login</option><option value="PASSWORD_RESET">Password reset</option><option value="REGISTRATION">Registration</option></select></div>
        <div className="field"><label htmlFor="verify-code">Six-digit code</label><input id="verify-code" inputMode="numeric" autoComplete="one-time-code" maxLength={6} pattern="[0-9]{6}" required {...verifyForm.register('code')} aria-invalid={Boolean(verifyForm.formState.errors.code)} aria-describedby={verifyForm.formState.errors.code ? 'verify-code-error' : undefined} />{verifyForm.formState.errors.code && <FieldError id="verify-code" error={verifyForm.formState.errors.code} />}</div>
        <FormError error={verifyError} />
        {verifyResult && <p className="notice" role="status">Code verified at {new Date(verifyResult.consumed_at).toLocaleString()}.</p>}
        <button className="button button-primary" type="submit" disabled={verifyForm.formState.isSubmitting}>{verifyForm.formState.isSubmitting ? 'Verifying…' : 'Verify code'}</button>
      </form>
      <div className="auth-links"><Link to="/login">Back to sign in</Link></div>
    </AuthLayout>
  );
}

export function PublicSchedulesPage() {
  const [filters, setFilters] = useState({ zone_code: '', stream_code: '' });
  const schedules = useQuery({
    queryKey: ['public-schedules', filters],
    queryFn: () => get('/schedules/public', filters),
  });

  return (
    <main className="public-page">
      <header className="public-page-header">
        <div><p className="eyebrow">Public service</p><h1>Collection schedules</h1><p>Browse upcoming service by zone and waste stream.</p></div>
        <div className="public-auth-links"><Link className="button button-secondary" to="/login">Sign in</Link><Link className="button button-primary" to="/register">Create account</Link></div>
      </header>
      <section className="panel">
        <form className="filter-form" method="get" onSubmit={(event) => {
          event.preventDefault();
          const data = new FormData(event.currentTarget);
          setFilters({ zone_code: data.get('zone_code') || '', stream_code: data.get('stream_code') || '' });
        }}>
          <div className="field"><label htmlFor="schedule-zone">Zone code</label><input id="schedule-zone" name="zone_code" autoCapitalize="characters" /></div>
          <div className="field"><label htmlFor="schedule-stream">Waste stream</label><input id="schedule-stream" name="stream_code" autoCapitalize="characters" /></div>
          <button className="button button-primary" type="submit">Apply filters</button>
        </form>
        {schedules.isLoading ? <LoadingState label="Loading schedules…" /> : schedules.isError ? <ErrorState error={schedules.error} onRetry={() => schedules.refetch()} /> : (
          <DataTable
            caption="Public collection schedule"
            rows={schedules.data || []}
            columns={[
              { key: 'zone_name', label: 'Zone' },
              { key: 'stream_name', label: 'Waste stream' },
              { key: 'route_name', label: 'Route' },
              { key: 'day_of_week', label: 'Day', render: (value) => ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'][Number(value) - 1] || value },
              { key: 'shift_start', label: 'Start' },
              { key: 'shift_end', label: 'End' },
              { key: 'frequency', label: 'Frequency' },
              { key: 'effective_from', label: 'From' },
              { key: 'effective_to', label: 'Until' },
            ]}
          />
        )}
      </section>
    </main>
  );
}
