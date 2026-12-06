# Web integration
Copy the selected assets into your site assets folder. Keep the icon-only mark for the favicon and the horizontal lockup for navigation. Use the reverse lockup on dark backgrounds.

```html
<link rel="icon" href="/assets/favicon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="/assets/icon-180.png">
<meta property="og:image" content="https://openapplybot.pages.dev/assets/og-default-dark.png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
```
The paths above are suggested deployment destinations, not existing URLs. Use absolute URLs for social images and verify after deploying. Keep alt text concise: OpenApplyBot. Avoid combining a visible wordmark and redundant alt text. Use dedicated social cards for internships, companies and tracker. Favicon and PWA assets are provided; app installability itself is not asserted.
