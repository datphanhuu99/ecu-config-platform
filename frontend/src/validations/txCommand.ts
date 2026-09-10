import { z } from 'zod';
import { maxValueForSize } from '../utils/hexUtils';
import { TxPayload } from '../types';

/** Payload values are entered as plain decimal strings (inputs filter to digits). */
const DECIMAL_RE = /^[0-9]+$/;

/** CMD opcode occupies exactly 1 byte in the UART frame. */
export const MAX_OPCODE = 255;

export const normalizeOpcode = (raw: string): string => raw.replace(/\s+/g, '');

const payloadOptionBaseSchema = z.object({
  id: z.number().optional(),
  name: z.string(),
  value: z.string(),
});

const payloadFieldBaseSchema = z.object({
  id: z.number().optional(),
  name: z.string().trim().min(1, 'Every payload field must have a Name.'),
  size: z.string(),
  description: z.string(),
  type: z.enum(['SELECT', 'INPUT']),
  value: z.string(),
  options: z.array(payloadOptionBaseSchema),
});

/**
 * Per-field rules live in superRefine rather than as declarative `.max()` checks
 * because the allowed range depends on a sibling field: `size` (in bytes) decides
 * the ceiling via maxValueForSize(). Each branch returns after adding an issue so
 * a field reports only its first problem — matching how the form surfaces errors
 * (one toast, see firstIssueMessage).
 */
export const payloadFieldSchema = payloadFieldBaseSchema.superRefine((field, ctx) => {
  const addIssue = (message: string, path: (string | number)[]) =>
    ctx.addIssue({ code: 'custom', message, path });

  const size = parseInt(field.size, 10);
  if (!Number.isInteger(size) || size < 1) {
    addIssue(`Field "${field.name || '(unnamed)'}" must have Size >= 1.`, ['size']);
    return;
  }

  const max = maxValueForSize(size);

  if (field.type === 'SELECT') {
    if (field.options.length === 0) {
      addIssue(`Field "${field.name}" is type SELECT but has no options.`, ['options']);
      return;
    }

    const seenNames = new Set<string>();
    for (const [i, option] of field.options.entries()) {
      const trimmedName = option.name.trim();
      if (!trimmedName) {
        addIssue(`Field "${field.name}" has an option with empty Name.`, ['options', i, 'name']);
        return;
      }
      const lowerName = trimmedName.toLowerCase();
      if (seenNames.has(lowerName)) {
        addIssue(
          `Option "${option.name}" in field "${field.name}" is duplicated. Option names must be unique within a field.`,
          ['options', i, 'name'],
        );
        return;
      }
      seenNames.add(lowerName);

      if (!DECIMAL_RE.test(option.value)) {
        addIssue(`Option "${option.name}" in field "${field.name}" must be a decimal number.`, ['options', i, 'value']);
        return;
      }
      const value = parseInt(option.value, 10);
      if (value > max) {
        addIssue(
          `Option "${option.name}" in field "${field.name}" exceeds max value ${max} for size ${size}.`,
          ['options', i, 'value'],
        );
        return;
      }
    }
    return;
  }

  // INPUT: default value is optional, but must fit the field's byte size when given.
  if (field.value.trim() === '') return;

  if (!DECIMAL_RE.test(field.value)) {
    addIssue(`Default value of field "${field.name}" must be a decimal number.`, ['value']);
    return;
  }
  if (parseInt(field.value, 10) > max) {
    addIssue(`Default value of field "${field.name}" exceeds max value ${max} for size ${size}.`, ['value']);
  }
});

/**
 * Whole TX command form. Key order matters: Zod reports issues in shape order, and
 * the UI shows only the first one — so name → id → fields mirrors how a user reads
 * the form top to bottom.
 */
export const txCommandFormSchema = z.object({
  name: z.string().trim().min(1, 'Please enter a Command Name.'),
  opcode: z.string().refine(raw => {
                                const code = normalizeOpcode(raw);
                                return code !== '' && DECIMAL_RE.test(code) && parseInt(code, 10) <= MAX_OPCODE;
                              }, `Invalid Opcode (must be a decimal number between 0 and ${MAX_OPCODE}).`),
  fields: z.array(payloadFieldSchema),
}).superRefine((val, ctx) => {
  const seenNames = new Set<string>();
  for (let i = 0; i < val.fields.length; i++) {
    const fName = val.fields[i].name.trim().toLowerCase();
    if (fName && seenNames.has(fName)) {
      ctx.addIssue({
        code: 'custom',
        message: `Duplicate payload name found: "${val.fields[i].name}". Payload names must be unique within a command.`,
        path: ['fields', i, 'name'],
      });
      return;
    }
    if (fName) seenNames.add(fName);
  }
});

/**
 * Value a user supplies for one payload field on the Sending screen. Built per
 * payload because the ceiling depends on that payload's byte size.
 */
export const payloadValueSchema = (payload: TxPayload) => {
  const max = maxValueForSize(payload.size);
  const message = `Invalid value for "${payload.name}" — must be 0-${max}.`;
  return z.string()
          .regex(DECIMAL_RE, message)
          .refine(value => Number(value) <= max, message);
};

/**
 * The form surfaces a single toast, so only the first issue is shown. Zod collects
 * every issue; taking issues[0] keeps that one-message-at-a-time behaviour.
 */
export const firstIssueMessage = (error: z.ZodError, fallback = 'Invalid data.'): string =>
  error.issues[0]?.message ?? fallback;

/** Form types are derived from the schemas so the two can never drift apart. */
export type OptionForm = z.infer<typeof payloadOptionBaseSchema>;
export type FieldForm = z.infer<typeof payloadFieldBaseSchema>;
