import { describe, it, expect } from 'vitest';
import { safeNumber, safeToFixed, formatCurrencyUSD, formatCurrencyINR, formatNumber } from '../utils/formatters';
import { extractErrorMessage } from '../utils/errors';

describe('Numeric Formatters Regression Tests', () => {
  it('safeNumber handles null, undefined, strings, and Decimals correctly', () => {
    expect(safeNumber(null)).toBe(0);
    expect(safeNumber(undefined)).toBe(0);
    expect(safeNumber('1200')).toBe(1200);
    expect(safeNumber('1200.50')).toBe(1200.5);
    expect(safeNumber('invalid', 99)).toBe(99);
    expect(safeNumber(NaN, 5)).toBe(5);
    expect(safeNumber(100.25)).toBe(100.25);
  });

  it('safeToFixed never throws .toFixed is not a function on string values', () => {
    // The exact error was: ((intermediate value) ?? 0).toFixed is not a function
    // where value was "0.0000" or similar string from backend Decimal
    expect(safeToFixed('0.0000', 4)).toBe('0.0000');
    expect(safeToFixed('12.3456', 2)).toBe('12.35');
    expect(safeToFixed(null, 4)).toBe('0.0000');
    expect(safeToFixed(undefined, 2)).toBe('0.00');
    expect(safeToFixed('not-a-number', 2, '0.00')).toBe('0.00');
  });

  it('formatCurrencyUSD produces valid currency representations', () => {
    expect(formatCurrencyUSD('15.5', 2)).toBe('$15.50');
    expect(formatCurrencyUSD('0.0000', 4)).toBe('$0.0000');
    expect(formatCurrencyUSD(null, 2)).toBe('$0.00');
  });

  it('formatCurrencyINR formats Indian currency properly', () => {
    const formatted = formatCurrencyINR(125000);
    expect(formatted).toContain('1,25,000');
  });
});

describe('Error Extractor Regression Tests', () => {
  it('extractErrorMessage handles the exact reported React object-child error', () => {
    // Exact reported error:
    // Objects are not valid as a React child (found: object with keys {type, loc, msg, input})
    const pydanticErrorObject = {
      type: 'missing',
      loc: ['body', 'password'],
      msg: 'Field required',
      input: null,
    };

    const message = extractErrorMessage(pydanticErrorObject);
    expect(typeof message).toBe('string');
    expect(message).toBe('password: Field required');
  });

  it('extractErrorMessage handles FastAPI 422 detail array of error objects', () => {
    const apiResponse = {
      response: {
        data: {
          detail: [
            {
              type: 'string_too_short',
              loc: ['body', 'email'],
              msg: 'String should have at least 3 characters',
              input: 'a',
            },
            {
              type: 'missing',
              loc: ['body', 'password'],
              msg: 'Field required',
              input: null,
            },
          ],
        },
      },
    };

    const message = extractErrorMessage(apiResponse);
    expect(typeof message).toBe('string');
    expect(message).toContain('email: String should have at least 3 characters');
    expect(message).toContain('password: Field required');
  });

  it('extractErrorMessage handles standard string detail and Error instances', () => {
    expect(extractErrorMessage({ response: { data: { detail: 'Unauthorized access' } } })).toBe('Unauthorized access');
    expect(extractErrorMessage(new Error('Network failure'))).toBe('Network failure');
    expect(extractErrorMessage('Direct error message')).toBe('Direct error message');
    expect(extractErrorMessage(null, 'Fallback')).toBe('Fallback');
  });

  it('extractErrorMessage unwraps AxiosError response.data.detail instead of generic Error.message', () => {
    // Exact reported case: AxiosError with message "Request failed with status code 403"
    // and response.data.detail "Self-approval violation: Requester cannot approve their own AI action request."
    const axiosError = new Error('Request failed with status code 403') as any;
    axiosError.response = {
      status: 403,
      data: {
        detail: 'Self-approval violation: Requester cannot approve their own AI action request.',
      },
    };

    const message = extractErrorMessage(axiosError);
    expect(message).toBe('Self-approval violation: Requester cannot approve their own AI action request.');
  });
});
