---
name: "Heimdall macOS Vibrancy"
description: "Native macOS Sonoma/Sequoia light-mode design system for Heimdall, a local Arch Linux system resource monitor."
---

## Overview

Heimdall brings the calm, tactile precision of a native macOS Sonoma/Sequoia utility—like Activity Monitor and System Settings—to a browser-based Linux workstation dashboard. Designed for developers and power users monitoring an Arch Linux machine on `127.0.0.1`, it pairs translucent frosted-glass toolbars and crisp 1px hairline borders with high-legibility tabular metrics and semantic Apple system colors.

The visual direction is **macOS Native Vibrancy & Glassmorphism**: light-mode window chrome with red/yellow/green traffic-light controls, subtle backdrop-blurred surfaces over soft neutral canvas tones, tight SF-style tracking on titles, and small uppercase grey section labels.

## Colors

Heimdall uses a neutral macOS light canvas (`#F5F5F7`) with pure white elevated cards (`#FFFFFF`) and translucent frosted-glass toolbars. Interactive primary actions and CPU/User metrics use Apple System Blue (`#007AFF` for charts/indicators, `#0066D6` for filled white-text buttons to ensure WCAG AA contrast). Semantic system hues are strictly functional:

- **Primary (`#0066D6` / `#007AFF`):** Primary actions (Open Dashboard, Load), active tab highlights, and CPU User load.
- **Success / Running (`#1E8E3E` / `#34C759`):** Live connection indicator, Running/Loaded status badges, Start actions, and RAM history.
- **Destructive / System (`#D92B22` / `#FF3B30`):** Stop/Kill/Free Port actions, Exited status, and CPU System (kernel) load.
- **Warning / Network (`#C86D00` / `#FF9F0A`):** Warning states and Network throughput charts.
- **GPU (`#8930B8` / `#AF52DE`):** GPU utilization, VRAM allocation, and GPU history charts.

```yaml
colors:
  system-blue: "#007AFF"
  system-green: "#34C759"
  system-red: "#FF3B30"
  system-orange: "#FF9F0A"
  system-purple: "#AF52DE"
  traffic-red: "#FF5F57"
  traffic-yellow: "#FEBC2E"
  traffic-green: "#28C840"
  light:
    primary: "#0066D6"
    on-primary: "#FFFFFF"
    primary-container: "#E5F1FF"
    on-primary-container: "#004493"
    secondary: "#5E626A"
    on-secondary: "#FFFFFF"
    secondary-container: "#E5E5EA"
    on-secondary-container: "#1D1D1F"
    success: "#1E8E3E"
    on-success: "#101010"
    success-container: "#E4F8E9"
    on-success-container: "#0F5B25"
    warning: "#B25E00"
    on-warning: "#FFFFFF"
    warning-container: "#FFF3E0"
    on-warning-container: "#7A3E00"
    error: "#D92B22"
    on-error: "#FFFFFF"
    error-container: "#FFE8E6"
    on-error-container: "#93000A"
    gpu: "#8930B8"
    on-gpu: "#FFFFFF"
    gpu-container: "#F5EAFA"
    on-gpu-container: "#5D1B82"
    background: "#F5F5F7"
    on-background: "#1D1D1F"
    surface: "#F5F5F7"
    surface-dim: "#E5E5EA"
    surface-bright: "#FFFFFF"
    surface-container-lowest: "#FFFFFF"
    surface-container-low: "#FAFAFC"
    surface-container: "#F2F2F7"
    surface-container-high: "#E8E8ED"
    surface-container-highest: "#DCDCE2"
    on-surface: "#1D1D1F"
    on-surface-variant: "#6E6E73"
    outline: "#86868B"
    outline-variant: "#D2D2D7"
    shadow: "#000000"
    scrim: "#000000"
  dark:
    primary: "#0A84FF"
    on-primary: "#1F1F1F"
    primary-container: "#003B7A"
    on-primary-container: "#D8E9FF"
    secondary: "#98989D"
    on-secondary: "#1C1C1E"
    secondary-container: "#2C2C2E"
    on-secondary-container: "#E5E5EA"
    success: "#30D158"
    on-success: "#003912"
    success-container: "#0F4D20"
    on-success-container: "#D1F7DB"
    warning: "#FF9F0A"
    on-warning: "#3B2000"
    warning-container: "#522D00"
    on-warning-container: "#FFE3B8"
    error: "#FF453A"
    on-error: "#242424"
    error-container: "#690005"
    on-error-container: "#FFDAD6"
    gpu: "#BF5AF2"
    on-gpu: "#222222"
    gpu-container: "#4A1B66"
    on-gpu-container: "#F3DCFF"
    background: "#1C1C1E"
    on-background: "#F5F5F7"
    surface: "#1C1C1E"
    surface-dim: "#141416"
    surface-bright: "#2C2C2E"
    surface-container-lowest: "#141416"
    surface-container-low: "#242426"
    surface-container: "#2C2C2E"
    surface-container-high: "#3A3A3C"
    surface-container-highest: "#48484A"
    on-surface: "#F5F5F7"
    on-surface-variant: "#AEAEB2"
    outline: "#8E8E93"
    outline-variant: "#38383A"
    shadow: "#000000"
    scrim: "#000000"
```

## Typography

Heimdall uses **Inter** as the closest Google Fonts match for Apple's San Francisco (SF Pro) system typography, paired with **JetBrains Mono** for kernel strings, PIDs, port numbers, and shell commands. All numeric readouts, percentages, timestamps, and table columns use `tabular-nums` so live values never jitter.

```yaml
typography:
  display-lg:
    fontFamily: "Inter"
    fontSize: 44px
    fontWeight: 700
    lineHeight: 50px
    letterSpacing: -1.1px
  display-lg-mobile:
    fontFamily: "Inter"
    fontSize: 30px
    fontWeight: 700
    lineHeight: 36px
    letterSpacing: -0.6px
  headline-lg:
    fontFamily: "Inter"
    fontSize: 30px
    fontWeight: 700
    lineHeight: 36px
    letterSpacing: -0.7px
  headline-md:
    fontFamily: "Inter"
    fontSize: 22px
    fontWeight: 600
    lineHeight: 28px
    letterSpacing: -0.4px
  title-lg:
    fontFamily: "Inter"
    fontSize: 17px
    fontWeight: 600
    lineHeight: 22px
    letterSpacing: -0.3px
  title-md:
    fontFamily: "Inter"
    fontSize: 15px
    fontWeight: 600
    lineHeight: 20px
    letterSpacing: -0.2px
  body-md:
    fontFamily: "Inter"
    fontSize: 14px
    fontWeight: 400
    lineHeight: 20px
    letterSpacing: -0.1px
  body-sm:
    fontFamily: "Inter"
    fontSize: 13px
    fontWeight: 400
    lineHeight: 18px
    letterSpacing: 0px
  label-lg:
    fontFamily: "Inter"
    fontSize: 13px
    fontWeight: 500
    lineHeight: 18px
    letterSpacing: -0.05px
  label-md:
    fontFamily: "Inter"
    fontSize: 12px
    fontWeight: 500
    lineHeight: 16px
    letterSpacing: 0px
  label-sm:
    fontFamily: "Inter"
    fontSize: 11px
    fontWeight: 600
    lineHeight: 14px
    letterSpacing: 0.6px
  mono-md:
    fontFamily: "JetBrains Mono"
    fontSize: 13px
    fontWeight: 400
    lineHeight: 18px
    letterSpacing: 0px
  mono-sm:
    fontFamily: "JetBrains Mono"
    fontSize: 12px
    fontWeight: 400
    lineHeight: 16px
    letterSpacing: 0px
```

## Layout & Spacing

Heimdall is designed for a **1440px Desktop Window** frame with generous macOS-style breathing room. The outer window sits on a subtle desktop backdrop or fills the viewport cleanly with a 52px frosted-glass top toolbar and a 1360px max-width content container with 24px horizontal padding and 20px–24px grid gaps.

```yaml
spacing:
  gutter-xs: 4px
  gutter-sm: 8px
  gutter-md: 12px
  gutter-lg: 16px
  gutter-xl: 24px
  section: 32px
  page-margin: 24px
```

## Elevation & Depth

Hierarchy relies on **Tonal Layering + Vibrancy + Soft Layered Shadows + 1px Hairline Borders**:
- **Window Frame:** `rounded-xl` (20px) with `border-light-outline-variant` (1px hairline) and a soft ambient window shadow (`0 20px 50px rgba(0,0,0,0.08), 0 1px 3px rgba(0,0,0,0.05)`).
- **Frosted-Glass Toolbar:** `bg-light-surface-bright/80 backdrop-blur-xl` with a `1px` bottom hairline border (`border-light-outline-variant/80`).
- **Cards & Grouped Lists:** `bg-light-surface-container-lowest` (`#FFFFFF`) with `1px` hairline border (`border-light-outline-variant/70`) and subtle `shadow-sm` (`0 1px 2px rgba(0,0,0,0.04)`).
- **Inset Tiles & Segmented Controls:** `bg-light-surface-container` (`#F2F2F7`) with active pills in `bg-light-surface-container-lowest` and a crisp `shadow-xs`.

## Shapes

Large, friendly macOS corner radii give every container a tactile native feel:
- Window frames and hero cards: `20px` (`rounded-xl`)
- Standard dashboard cards and grouped list panels: `16px` (`rounded-lg`)
- Core tiles, alert sheets, and inner panels: `12px` (`rounded-md`)
- Segmented controls, inputs, and standard buttons: `10px` (`rounded`)
- Badges, status pills, and pill buttons: `9999px` (`rounded-full`)

```yaml
rounded:
  sm: 6px
  DEFAULT: 10px
  md: 12px
  lg: 16px
  xl: 20px
  full: 9999px
```

## Motion & Micro-interaction

Interactions feel immediate and spring-like without distracting bounce. Buttons use a subtle `active:scale-[0.98]` press state, rows highlight smoothly on hover, and tabs/toggles transition within 150ms.

```yaml
motion:
  state-change:
    duration: 120ms
    delay: 0ms
    timingFunction: ease-out
  surface-enter:
    duration: 220ms
    delay: 0ms
    timingFunction: cubic-bezier(0.2, 0, 0, 1)
  surface-exit:
    duration: 150ms
    delay: 0ms
    timingFunction: cubic-bezier(0.3, 0, 1, 1)
```

## Voice & Content Strategy

- **Tone of voice:** Calm, technical, concise, and local-first. Never promotional or chatty.
- **Capitalisation:** Sentence case for descriptions and alert copy; Title Case for screen titles, tab labels, and action buttons (`Open Dashboard`, `Free Port`, `View Ports`); UPPERCASE for small grey section headers (`SYSTEM RESOURCES`, `CPU CORES`, `LOCAL AI MODELS`).
- **Terminology:** Always use real Linux/Arch terminology (`arch-workstation`, `6.12.8-arch1-1`, `PID`, `SIGTERM`, `VRAM`, `IOPS`, `Ollama`, `Conda`).
- **Numbers & units:** Always `tabular-nums`, 1 decimal place for GB/MB/s/percentages where appropriate (e.g. `42.8%`, `18.4 / 64.0 GB`), integer for ports and PIDs.

## Components

Component implementations live as individual HTML sticker sheet files in
`components/`. Each file contains the canonical, styled HTML components with
`<!-- COMPONENT: name -->` comment markers. Read each file before use.

- **Button** → `@components/button.html` — `button-primary`, `button-icon`, `button-with-icon`
- **Card** → `@components/card.html` — `card-elevated`, `card-action`, `card-interactive`, `card-interactive-2`
- **Modal** → `@components/modal.html` — `modal-standard`, `modal-alert`, `modal-drawer`
- **Table** → `@components/table.html` — `table-standard`, `table-interactive`, `table-selectable`
- **Tabs** → `@components/tabs.html` — `tabs-horizontal`, `tabs-with-icon`
