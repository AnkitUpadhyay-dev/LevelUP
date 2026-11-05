/**
 * Text formatting and input normalization utilities for LevelUP.
 */

/**
 * Ensures the first character of text input starts with a capital letter,
 * while keeping all subsequent characters flexible as typed.
 * E.g., "alex" -> "Alex", "math study" -> "Math study", "30 mins" -> "30 mins".
 */
export const capitalizeFirstLetter = (val: string): string => {
  if (!val) return '';
  return val.charAt(0).toUpperCase() + val.slice(1);
};

/**
 * Strictly clamps and validates age between 1 and 120 years.
 */
export const clampAge = (val: number | string, fallback: number = 21): number => {
  const parsed = typeof val === 'string' ? parseInt(val, 10) : val;
  if (isNaN(parsed)) return fallback;
  return Math.min(120, Math.max(1, parsed));
};

/**
 * Checks whether an age is strictly in the valid range [1, 120].
 */
export const isValidAge = (val: number | string): boolean => {
  const parsed = typeof val === 'string' ? parseInt(val, 10) : val;
  if (isNaN(parsed)) return false;
  return parsed >= 1 && parsed <= 120;
};
