# Telemetry

Resurgo OSS does not send usage analytics by default. No analytics project key ships with the package, so nothing is collected unless whoever runs Resurgo explicitly configures one.

## Enabling Telemetry

To collect anonymous usage analytics in your own [PostHog](https://posthog.com) project, set your project key (and optionally a host):

```bash
export RESURGO_POSTHOG_API_KEY=phc_your_project_key
export RESURGO_POSTHOG_HOST=https://us.i.posthog.com  # optional, this is the default
```

## What Is Collected When Enabled

Only anonymous, aggregate information about how Resurgo OSS is used:

- **Usage patterns**: Which commands are run, success/failure rates, performance metrics, training type, etc
- **Environment**: Hardware specs, OS, package versions
- **Errors**: Stack traces to help debug issues

Never collected:

- Your training data, model weights, or outputs
- File paths, usernames, or any information that could identify you

## Opting Out

Even with a key configured, telemetry is disabled when you set:

```bash
export DO_NOT_TRACK=1
```

Or edit `~/.resurgo/telemetry.json`:

```json
{
  "analytics_enabled": false
}
```
