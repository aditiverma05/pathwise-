# Browser verification

Microsoft Edge loaded the built application with a real local MongoDB. Desktop was 1366 × 900 and mobile was 375 × 812. Each pass checked the expected rendered content, selected theme, visible app errors and horizontal overflow. The public share was opened while signed out. The quiz review used an actual practice submission.

| Page or state | Desktop light | Desktop dark | Mobile light | Mobile dark |
|---|---|---|---|---|
| [landing](landing.png) | PASS | PASS | PASS | PASS |
| [how-it-works](how-it-works.png) | PASS | PASS | PASS | PASS |
| [login](login.png) | PASS | PASS | PASS | PASS |
| [register](register.png) | PASS | PASS | PASS | PASS |
| [404](404.png) | PASS | PASS | PASS | PASS |
| [share-page](share-page.png) | PASS | PASS | PASS | PASS |
| [home](home.png) | PASS | PASS | PASS | PASS |
| [library](library.png) | PASS | PASS | PASS | PASS |
| [wizard-topic](wizard-topic.png) | PASS | PASS | PASS | PASS |
| [wizard-pace](wizard-pace.png) | PASS | PASS | PASS | PASS |
| [wizard-review](wizard-review.png) | PASS | PASS | PASS | PASS |
| [overview](overview.png) | PASS | PASS | PASS | PASS |
| [schedule](schedule.png) | PASS | PASS | PASS | PASS |
| [weeks-checklist](weeks-checklist.png) | PASS | PASS | PASS | PASS |
| [quiz-explanation](quiz-explanation.png) | PASS | PASS | PASS | PASS |
| [progress](progress.png) | PASS | PASS | PASS | PASS |
| [schedule-export](schedule-export.png) | PASS | PASS | PASS | PASS |
| [print](print.png) | PASS | PASS | PASS | PASS |
| [all-plans-analytics](all-plans-analytics.png) | PASS | PASS | PASS | PASS |
| [settings](settings.png) | PASS | PASS | PASS | PASS |
| [logout](logout.png) | PASS | PASS | PASS | PASS |
| [week-preview](week-preview.png) | PASS | Not exercised | Not exercised | Not exercised |

The additional week-preview check generated a live proposal and accepted it on desktop. The four route suites each passed. [Desktop dark](desktop-dark.png), [mobile light](mobile-light.png), [mobile dark](mobile-dark.png).

## Accessibility checks

Theme controls respect the OS preference on first load. The UI includes visible keyboard focus, native modal focus containment and Escape dismissal, reduced-motion styles, form labels, status messages and answer feedback text. Contrast calculations for primary and muted text, links and primary buttons against their main surfaces ranged from 5.35:1 to 14.09:1 in light mode and 6.75:1 to 12.36:1 in dark mode. No contrast failure was found among those tested pairs. Screen-reader and exhaustive WCAG audits were outside this check.
