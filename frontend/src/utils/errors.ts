/**
 * Robust API and runtime error message extractor for HUMEEN OS.
 * Guarantees that raw error objects (such as FastAPI/Pydantic validation objects
 * with {type, loc, msg, input}) are never rendered directly as React children.
 */

export interface PydanticValidationError {
  type?: string;
  loc?: (string | number)[];
  msg?: string;
  input?: any;
  ctx?: Record<string, any>;
}

export function extractErrorMessage(
  error: unknown,
  fallbackMessage: string = 'An unexpected error occurred. Please try again.'
): string {
  if (!error) {
    return fallbackMessage;
  }

  // 1. Primitive string
  if (typeof error === 'string') {
    const trimmed = error.trim();
    return trimmed.length > 0 ? trimmed : fallbackMessage;
  }

  // 2. Check for Axios or HTTP response payload FIRST (takes precedence over generic error.message)
  if (typeof error === 'object' && error !== null) {
    const errObj = error as Record<string, any>;
    const responseData = errObj.response?.data || errObj.data;
    if (responseData) {
      return extractFromPayload(responseData, fallbackMessage);
    }
  }

  // 3. Standard Error instance (fallback when no API response payload exists)
  if (error instanceof Error) {
    return error.message || fallbackMessage;
  }

  // 4. Fallback for other objects
  if (typeof error === 'object') {
    return extractFromPayload(error, fallbackMessage);
  }

  // Fallback for numbers, booleans, symbols
  return String(error);
}

function extractFromPayload(payload: any, fallbackMessage: string): string {
  if (!payload) return fallbackMessage;

  if (typeof payload === 'string') {
    return payload.trim() || fallbackMessage;
  }

  // Handle FastAPI / Pydantic validation error lists: detail: [...]
  if (payload.detail !== undefined) {
    return formatDetail(payload.detail, fallbackMessage);
  }

  // Direct Pydantic error object: { type, loc, msg, input }
  if (payload.msg && (payload.loc || payload.type)) {
    return formatPydanticItem(payload);
  }

  if (typeof payload.message === 'string' && payload.message.trim()) {
    return payload.message.trim();
  }

  if (typeof payload.error === 'string' && payload.error.trim()) {
    return payload.error.trim();
  }

  if (typeof payload.error === 'object' && payload.error !== null) {
    return extractFromPayload(payload.error, fallbackMessage);
  }

  if (Array.isArray(payload)) {
    return formatArray(payload, fallbackMessage);
  }

  // Generic object with unknown properties: extract any string property or safe stringify
  try {
    const stringVals = Object.entries(payload)
      .filter(([_, v]) => typeof v === 'string')
      .map(([k, v]) => `${k}: ${v}`);
    if (stringVals.length > 0) {
      return stringVals.join(' • ');
    }
    return JSON.stringify(payload);
  } catch {
    return fallbackMessage;
  }
}

function formatDetail(detail: any, fallback: string): string {
  if (typeof detail === 'string') {
    return detail.trim() || fallback;
  }
  if (Array.isArray(detail)) {
    return formatArray(detail, fallback);
  }
  if (typeof detail === 'object' && detail !== null) {
    if (detail.msg) {
      return formatPydanticItem(detail);
    }
    if (detail.message) {
      return String(detail.message);
    }
    return JSON.stringify(detail);
  }
  return fallback;
}

function formatArray(items: any[], fallback: string): string {
  if (items.length === 0) return fallback;

  const messages: string[] = [];
  for (const item of items) {
    if (typeof item === 'string') {
      messages.push(item);
    } else if (typeof item === 'object' && item !== null) {
      if (item.msg) {
        messages.push(formatPydanticItem(item));
      } else if (item.message) {
        messages.push(String(item.message));
      } else {
        try {
          messages.push(JSON.stringify(item));
        } catch {
          // ignore
        }
      }
    }
  }

  return messages.length > 0 ? messages.join('; ') : fallback;
}

function formatPydanticItem(item: PydanticValidationError): string {
  const field = item.loc && item.loc.length > 0
    ? item.loc.filter((segment) => segment !== 'body').join('.')
    : '';
  const message = item.msg || 'Invalid field';
  return field ? `${field}: ${message}` : message;
}

export const formatApiError = extractErrorMessage;
