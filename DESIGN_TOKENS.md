# A.T. Field — Design Doctrine

Strict NERV-issue visual language for the **Weather Defiance Index**. Every UI
component must draw from these tokens. `theme.ts` is canonical; `tailwind.config.js`
mirrors the colors/fonts as NativeWind utility classes.

## Color

| Role | Token (theme.ts) | Tailwind class | Hex |
|------|------------------|----------------|-----|
| App background | `Color.void` | `bg-void` | `#000000` |
| Panel surface | `Color.panel` | `bg-panel` | `#0a0a0c` |
| Raised surface | `Color.panelRaised` | `bg-panel-raised` | `#121216` |
| Hairline / inert grid | `Color.line` | `border-line` | `#1c1c22` |
| Primary accent (NERV) | `Color.nervOrange` | `text-nerv` / `bg-nerv` | `#FF6600` |
| Hot accent | `Color.nervOrangeAlt` | `text-nerv-hot` | `#FF5500` |
| Alert / critical | `Color.alertRed` | `text-alert` | `#FF0033` |
| Stable metric | `Color.stableGreen` | `text-stable` | `#00FF66` |
| Warning / caution | `Color.warnYellow` | `text-warn` | `#FAD02C` |
| Body text | `Color.textPrimary` | `text-ink-primary` | `#F2F2F4` |
| Muted text | `Color.textMuted` | `text-ink-muted` | `#8A8A93` |

**Status mapping:** stable → lime, caution → honey yellow, alert → red. Use
`StatusColor[status]`.

## Typography

Heavy, condensed, **uppercase**, wide-tracked — `font-black tracking-wider uppercase`.
Wire `FontFamily.sans` to a real condensed face (Oswald / Bebas Neue / Roboto
Condensed) in your Expo font loader. Use presets from `Type` rather than ad-hoc sizes.

- `Type.display` — the Defiance Index hero numeral
- `Type.heading` — section headers
- `Type.label` — small tracked uppercase labels/units
- `Type.metric` — mono numeric readouts
- `Type.badge` — warning badge text
- `Type.body` — running text

NativeWind equivalent: `font-sans text-2xl tracking-wider uppercase text-ink-primary`.

## Geometry

Sharp and geometric. **No rounded corners** — `Radius.none` (0). A 2px `cut`
chamfer is the *maximum* allowed softness. Default border weight is **2px**
(`border` → `Border.standard`); `hairline` (1px) for dividers, `heavy` (4px) for
active/selected frames.

Spacing follows a 4pt grid (`Space.xs…xxl` = 4/8/16/24/32/48).

## Aesthetic rules

- **Panels:** muted `panel` surface + sharp 2px border (`Recipe.panel`).
- **Warning badges:** absolute-positioned, anchored to a corner, no radius
  (`Recipe.badge`). Pair with `bg-alert` or `bg-warn` and `text-inverse`.
- **Blinking text:** alerts blink — `Motion.blink` (700ms, opacity 1↔0.15). On
  device, drive with Reanimated; the `animate-blink` class exists for web preview.
- **Hex grids:** interlocking hexagonal borders/grids as decoration, drawn with
  `Color.line` (inert) or a low-opacity `nerv` (active).
- **Contrast:** vibrant accents only on `void`/`panel`. Never accent-on-accent.

## Usage

```tsx
import { Color, Type, Recipe } from './theme';

<View style={Recipe.panel}>
  <Text style={Type.label}>DEFIANCE INDEX</Text>
  <Text style={Type.display}>147</Text>
</View>

// or with NativeWind classes
<View className="bg-panel border border-line p-md">
  <Text className="font-sans text-ink-muted tracking-wider uppercase">Defiance Index</Text>
</View>
```
