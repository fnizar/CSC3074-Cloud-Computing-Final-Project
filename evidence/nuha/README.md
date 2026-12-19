# Nuha's evidence

Screenshots of the live site on AWS, taken 19 December 2026 through the load balancer (public pages only, logged out). A script also sent 30 requests to /health: 15 answered from us-east-1a and 15 from us-east-1b.

| File | What it shows | Test |
|---|---|---|
| [01-home.png](01-home.png) | Home page on the live load balancer: hero, search and filters | T1 |
| [02-events-list.png](02-events-list.png) | Event list with seat counts, Almost full and Full badges, likes and Share buttons | T1 |
| [03-footer-instance-us-east-1a.png](03-footer-instance-us-east-1a.png) | Footer: page served by instance i-0f73e049061725957 in us-east-1a, version 5e4afb6 | T2 |
| [03-footer-instance-us-east-1b.png](03-footer-instance-us-east-1b.png) | Footer: same page served by instance i-077ebdac2beafbaa8 in us-east-1b, version 5e4afb6 | T2 |
| [04-event-detail.png](04-event-detail.png) | Event detail: building, directions, seats left, Share, log-in prompt to register or like | T1 |
| [05-event-venue-map.png](05-event-venue-map.png) | Event page campus map with the building highlighted | T1 |
| [06-campus-map.png](06-campus-map.png) | Campus map page with upcoming-event counts per building | T1 |
| [07-health.png](07-health.png) | /health through the load balancer: status ok, database reachable | T2 |
| [08-login-page.png](08-login-page.png) | Log-in page (email and password, link to create an account) | T1 |
| [09-past-events.png](09-past-events.png) | Past events archive page | T1 |
| [10-mobile-event-detail.png](10-mobile-event-detail.png) | Event detail on a phone-width screen | T1 |
| [11-custom-404-page.png](11-custom-404-page.png) | Custom 404 page (wrong address) with the footer showing the serving instance | T1 |
