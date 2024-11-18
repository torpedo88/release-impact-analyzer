<!-- release-impact-analyzer -->
# Release Impact Report 🔴

**Risk Level:** HIGH | **Changed:** user-service | **Total Impacted:** 4

## Impact Map

```
[CHANGED] user-service (helm: user-svc)
  [dist=1] auth-service (helm: auth-svc)
  [dist=1] api-gateway (helm: api-gateway)
  [dist=1] notification-service (helm: notification-svc)
    [dist=2] api-gateway (helm: api-gateway)
```

## Impacted Services

| Service | Impact | Distance | Helm Release |
|---------|--------|----------|--------------|
| user-service | direct | 0 | `user-svc` |
| api-gateway | downstream | 1 | `api-gateway` |
| auth-service | downstream | 1 | `auth-svc` |
| notification-service | downstream | 1 | `notification-svc` |

## Risk Zones

These services are direct dependents and should be monitored closely:

- api-gateway
- auth-service
- notification-service

## Helm Releases to Monitor

- `api-gateway`
- `auth-svc`
- `notification-svc`
- `user-svc`

## Infrastructure in Blast Radius

- postgres
- redis
- sqs
