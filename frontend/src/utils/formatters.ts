/**
 * Safe numeric and currency formatting utilities for HUMEEN OS.
 * Normalizes values across strings, Decimals, nulls, NaNs, and unexpected objects.
 */

export function safeNumber(value: unknown, fallback: number = 0): number {
  if (value === null || value === undefined) {
    return fallback;
  }
  if (typeof value === 'number') {
    return Number.isFinite(value) ? value : fallback;
  }
  if (typeof value === 'string') {
    const trimmed = value.trim();
    if (trimmed === '') return fallback;
    const parsed = Number(trimmed);
    return Number.isFinite(parsed) ? parsed : fallback;
  }
  if (typeof value === 'boolean') {
    return value ? 1 : 0;
  }
  if (typeof value === 'bigint') {
    return Number(value);
  }
  return fallback;
}

export function safeToFixed(
  value: unknown,
  fractionDigits: number = 2,
  fallback?: string
): string {
  try {
    const num = safeNumber(value, NaN);
    if (Number.isNaN(num)) {
      return fallback !== undefined ? fallback : (0).toFixed(fractionDigits);
    }
    return num.toFixed(fractionDigits);
  } catch {
    return fallback !== undefined ? fallback : (0).toFixed(fractionDigits);
  }
}

export function formatCurrencyUSD(value: unknown, fractionDigits: number = 2): string {
  const formatted = safeToFixed(value, fractionDigits);
  return `$${formatted}`;
}

export function formatCurrencyINR(value: unknown, includeDecimals: boolean = false): string {
  const num = safeNumber(value, 0);
  try {
    return new Intl.NumberFormat('en-IN', {
      style: 'currency',
      currency: 'INR',
      maximumFractionDigits: includeDecimals ? 2 : 0,
      minimumFractionDigits: includeDecimals ? 2 : 0,
    }).format(num);
  } catch (err) {
    return `₹${safeToFixed(num, includeDecimals ? 2 : 0)}`;
  }
}

export function formatNumber(value: unknown, fractionDigits?: number): string {
  const num = safeNumber(value, 0);
  try {
    return new Intl.NumberFormat('en-IN', {
      maximumFractionDigits: fractionDigits ?? 2,
    }).format(num);
  } catch {
    return String(num);
  }
}
