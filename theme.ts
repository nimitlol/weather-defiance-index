/**
 * A.T. FIELD — Weather Defiance Index
 * ====================================
 * Design tokens. Single source of truth for the NERV-issue visual language.
 *
 * tailwind.config.js mirrors the COLOR values for utility classes, but this
 * file is canonical: import tokens here for anything Tailwind can't express
 * (animated style objects, typography presets, border treatments).
 *
 * Doctrine: pure void backgrounds, high-vibrancy tactical accents, heavy
 * condensed uppercase type, sharp geometry. No soft corners. No pastels.
 */

import { TextStyle, ViewStyle } from 'react-native';

/* ------------------------------------------------------------------ *
 * COLOR
 * ------------------------------------------------------------------ */
export const Color = {
  // Surfaces
  void: '#000000',        // pure deep black — primary app background
  panel: '#0a0a0c',       // muted dark slate-gray — cards / panels
  panelRaised: '#121216', // one step up from panel for nested surfaces
  line: '#1c1c22',        // hairline dividers / inert hex grid strokes

  // Primary accents — NERV
  nervOrange: '#FF6600',  // primary action / active state
  nervOrangeAlt: '#FF5500', // hotter orange for emphasis / gradients
  alertRed: '#FF0033',    // alerts, criticals, "pattern blue" warnings

  // Secondary accents
  stableGreen: '#00FF66', // tactical lime — stable / nominal metrics
  warnYellow: '#FAD02C',  // honey yellow — warnings / caution

  // Text
  textPrimary: '#F2F2F4', // near-white body / readout text on void
  textMuted: '#8A8A93',   // de-emphasized labels, units
  textInverse: '#000000', // text on top of a vibrant accent fill
} as const;

/** Status → color helper for metric components. */
export const StatusColor = {
  stable: Color.stableGreen,
  caution: Color.warnYellow,
  alert: Color.alertRed,
} as const;

export type Status = keyof typeof StatusColor;

/* ------------------------------------------------------------------ *
 * TYPOGRAPHY
 * ------------------------------------------------------------------ *
 * Strict, heavy, condensed sans. Map FontFamily.sans to a real condensed
 * face (e.g. 'Oswald', 'BebasNeue', or 'RobotoCondensed') in your Expo
 * font loader; the keys below are what components reference.
 */
export const FontFamily = {
  sans: 'Oswald_700Bold',     // default heavy condensed face
  sansBlack: 'Oswald_700Bold',// heaviest weight available
  mono: 'SpaceMono',          // numeric readouts / telemetry
} as const;

/**
 * Typography presets — apply with the spread operator on a <Text>.
 * All display/label type is uppercase, wide-tracked, and maximally heavy
 * per the doctrine (font-black tracking-wider uppercase).
 */
export const Type: Record<string, TextStyle> = {
  // Hero numeric — the Defiance Index itself
  display: {
    fontFamily: FontFamily.sansBlack,
    fontSize: 64,
    lineHeight: 64,
    letterSpacing: 2,
    textTransform: 'uppercase',
    color: Color.textPrimary,
  },
  heading: {
    fontFamily: FontFamily.sansBlack,
    fontSize: 24,
    lineHeight: 28,
    letterSpacing: 3,
    textTransform: 'uppercase',
    color: Color.textPrimary,
  },
  label: {
    fontFamily: FontFamily.sans,
    fontSize: 12,
    lineHeight: 14,
    letterSpacing: 3,
    textTransform: 'uppercase',
    color: Color.textMuted,
  },
  // Large metric readout
  metric: {
    fontFamily: FontFamily.mono,
    fontSize: 32,
    lineHeight: 34,
    letterSpacing: 1,
    color: Color.textPrimary,
  },
  badge: {
    fontFamily: FontFamily.sansBlack,
    fontSize: 10,
    lineHeight: 11,
    letterSpacing: 2,
    textTransform: 'uppercase',
  },
  body: {
    fontFamily: FontFamily.sans,
    fontSize: 14,
    lineHeight: 20,
    letterSpacing: 0.5,
    color: Color.textPrimary,
  },
} as const;

/* ------------------------------------------------------------------ *
 * GEOMETRY — borders, radii, spacing
 * ------------------------------------------------------------------ *
 * Sharp and geometric. Radius is effectively zero; we use a 2px "cut"
 * only where a hard chamfer reads better than a true 90° corner.
 */
export const Radius = {
  none: 0,
  cut: 2,   // minimal chamfer — the maximum allowed softness
} as const;

export const Border = {
  hairline: 1,
  standard: 2, // default tactical border weight
  heavy: 4,    // emphasis frames / active selection
} as const;

/** 4pt base grid. */
export const Space = {
  xs: 4,
  sm: 8,
  md: 16,
  lg: 24,
  xl: 32,
  xxl: 48,
} as const;

/* ------------------------------------------------------------------ *
 * MOTION
 * ------------------------------------------------------------------ *
 * Blinking warning text + scanline pulses. RN animation runs through
 * Reanimated; these are the canonical durations/opacities to drive it.
 */
export const Motion = {
  blink: { durationMs: 700, minOpacity: 0.15, maxOpacity: 1 }, // alert text
  pulse: { durationMs: 1400, minOpacity: 0.4, maxOpacity: 1 },  // idle telemetry
  scan: { durationMs: 2600 },                                    // grid sweep
} as const;

/* ------------------------------------------------------------------ *
 * RECIPES — composed style fragments for recurring patterns
 * ------------------------------------------------------------------ */
export const Recipe = {
  /** Standard NERV panel: muted surface, sharp 2px tactical border. */
  panel: {
    backgroundColor: Color.panel,
    borderColor: Color.line,
    borderWidth: Border.standard,
    borderRadius: Radius.none,
  } satisfies ViewStyle,

  /** Absolute-positioned warning badge anchored top-right of its parent. */
  badge: {
    position: 'absolute',
    top: -Border.standard,
    right: -Border.standard,
    paddingHorizontal: Space.sm,
    paddingVertical: Space.xs,
    borderRadius: Radius.none,
  } satisfies ViewStyle,
} as const;

export const Theme = {
  Color,
  StatusColor,
  FontFamily,
  Type,
  Radius,
  Border,
  Space,
  Motion,
  Recipe,
} as const;

export default Theme;
