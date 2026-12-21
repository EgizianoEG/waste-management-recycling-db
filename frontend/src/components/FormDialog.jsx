import { useEffect, useMemo, useState } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { useQuery } from '@tanstack/react-query';
import { get } from '../api/client.js';
import ModalDialog from './ModalDialog.jsx';

function buildSchema(fields) {
  return z.object(Object.fromEntries(fields.map((field) => {
    let schema;
    if (field.type === 'checkbox') {
      schema = z.boolean();
    } else if (field.type === 'number') {
      let numberSchema = z.number({ error: `${field.label} must be a number.` });
      if (field.min !== undefined) {
        numberSchema = field.exclusiveMin
          ? numberSchema.gt(field.min, `${field.label} must be greater than ${field.min}.`)
          : numberSchema.min(field.min, `${field.label} must be at least ${field.min}.`);
      }
      if (field.max !== undefined) numberSchema = numberSchema.max(field.max, `${field.label} must be no more than ${field.max}.`);
      schema = z.preprocess(
        (value) => value === '' || value === null || value === undefined ? undefined : Number(value),
        field.required ? numberSchema : numberSchema.optional().nullable(),
      );
    } else {
      schema = z.string();
      if (field.required) schema = schema.trim().min(1, `${field.label} is required.`);
      if (field.maxLength) schema = schema.max(field.maxLength, `${field.label} must be ${field.maxLength} characters or fewer.`);
    }
    if (!field.required && field.type !== 'checkbox' && field.type !== 'number') schema = schema.optional().nullable();
    return [field.name, schema];
  })));
}

function InputField({ field, register, errors, controlId }) {
  const optionsQuery = useQuery({
    queryKey: ['field-options', field.optionsEndpoint],
    queryFn: () => get(field.optionsEndpoint),
    enabled: Boolean(field.optionsEndpoint),
    staleTime: 60_000,
  });
  const error = errors[field.name];
  const describedBy = [field.hint && `${controlId}-hint`, error && `${controlId}-error`].filter(Boolean).join(' ');
  const common = {
    id: controlId,
    ...register(field.name, field.type === 'number'
      ? { setValueAs: (value) => value === '' ? undefined : Number(value) }
      : {}),
    'aria-invalid': Boolean(error),
    'aria-describedby': describedBy || undefined,
    required: Boolean(field.required),
  };

  return (
    <div className="field">
      <label htmlFor={controlId}>
        {field.label}{field.required && <span className="required-mark" aria-hidden="true"> *</span>}
      </label>
      {field.hint && <p className="field-hint" id={`${controlId}-hint`}>{field.hint}</p>}
      {field.type === 'select' ? (
        <select {...common}>
          <option value="">Choose {field.label.toLowerCase()}</option>
          {(field.options || optionsQuery.data?.items || optionsQuery.data || []).map((option) => {
            const value = typeof option === 'object' ? option.value ?? option[field.valueKey || 'id'] : option;
            const label = typeof option === 'object' ? option.label ?? option[field.labelKey || 'name'] : option;
            return <option key={value} value={value}>{label}</option>;
          })}
        </select>
      ) : field.type === 'textarea' ? (
        <textarea {...common} rows={4} maxLength={field.maxLength} />
      ) : field.type === 'checkbox' ? (
        <input type="checkbox" {...register(field.name)} id={controlId} />
      ) : (
        <input
          {...common}
          type={field.type || 'text'}
          min={field.min}
          max={field.max}
          step={field.step}
          maxLength={field.maxLength}
          autoComplete={field.autoComplete}
          inputMode={field.inputMode}
          autoCapitalize={field.type === 'email' || field.type === 'url' ? 'none' : undefined}
          spellCheck={field.type === 'url' ? false : undefined}
        />
      )}
      {error && <p className="field-error" id={`${controlId}-error`}>{error.message}</p>}
      {field.optionsEndpoint && optionsQuery.isError && (
        <div className="field-error" role="alert">
          <p>{optionsQuery.error.message}</p>
          <button className="button button-quiet" type="button" disabled={optionsQuery.isFetching} onClick={() => optionsQuery.refetch()}>
            {optionsQuery.isFetching ? 'Retrying…' : 'Retry loading options'}
          </button>
        </div>
      )}
    </div>
  );
}

export default function FormDialog({
  open,
  title,
  fields = [],
  initialValues,
  submitLabel,
  isPending,
  error,
  onClose,
  onSubmit,
}) {
  const [submitError, setSubmitError] = useState(null);
  const schema = useMemo(() => buildSchema(fields), [fields]);
  const defaults = useMemo(() => Object.fromEntries(fields.map((field) => {
    const raw = initialValues?.[field.name];
    if (field.type === 'checkbox') return [field.name, Boolean(raw)];
    if (field.type === 'number') return [field.name, raw !== null && raw !== undefined && raw !== '' ? Number(raw) : ''];
    return [field.name, raw !== null && raw !== undefined ? String(raw) : ''];
  })), [fields, initialValues]);
  const {
    register,
    handleSubmit,
    reset,
    setError,
    clearErrors,
    formState: { errors },
  } = useForm({
    resolver: zodResolver(schema),
    defaultValues: defaults,
  });

  useEffect(() => {
    reset(defaults);
    if (open) setSubmitError(null);
  }, [defaults, open, reset]);

  async function submit(values) {
    setSubmitError(null);
    clearErrors();
    const cleaned = Object.fromEntries(Object.entries(values).filter(([, value]) => value !== '' && value !== undefined));
    try {
      await onSubmit(cleaned);
    } catch (requestError) {
      setSubmitError(requestError);
      if (requestError.status === 422 && Array.isArray(requestError.details)) {
        requestError.details.forEach((detail) => {
          const fieldName = String(detail.field || '').split('.').pop();
          if (fields.some((field) => field.name === fieldName)) {
            setError(fieldName, { type: 'server', message: detail.message });
          }
        });
      }
    }
  }

  return (
    <ModalDialog open={open} title={title} onClose={onClose} className="form-dialog">
      <form className="record-form" method="post" onSubmit={handleSubmit(submit)} aria-label={title}>
        {fields.map((field) => (
          <InputField
            key={field.name}
            field={field}
            register={register}
            errors={errors}
            controlId={`field-${field.name}`}
          />
        ))}
        {(submitError || error) && <p className="form-error" role="alert">{(submitError || error).message}</p>}
        <div className="form-actions">
          <button className="button button-secondary" type="button" onClick={onClose}>Cancel</button>
          <button className="button button-primary" type="submit" disabled={isPending}>
            {isPending ? 'Saving…' : submitLabel}
          </button>
        </div>
      </form>
    </ModalDialog>
  );
}
