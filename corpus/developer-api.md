---
id: developer-api
title: Halden Developer API
effective: 2026-05-01
---
## Access
The Halden Developer API is free for personal use. Commercial use requires a partner agreement with Halden. Personal access tokens are created in the Halden app under Settings > Developer and expire after 90 days.

## Rate limits
Each token can make 60 requests per minute, with bursts of up to 10 requests per second. Requests over the limit receive HTTP status 429.

## What the API can do
The API can read and change thermostat settings, read air quality readings, and read lock status and activity. For security, the API cannot unlock a Halden Lock or turn off a Halden Cam privacy shutter.

## Webhooks
Webhooks send events such as a door unlocking or a thermostat mode change. Failed webhook deliveries are retried with exponential backoff for up to 24 hours.
