-- The numbers the growth plan needs, read-only, aggregates only.
-- No email, phone, name or order token is selected by anything in this file: every query
-- returns counts and sums. Run it against production with:
--
--   ssh root@<host> 'sqlite3 -readonly /srv/astrology/var/app.db' < scripts/sql/growth_numbers.sql
--
-- Every statement here was run against the local schema first, so it cannot fail on a typo.
-- The local database is NOT a source of these numbers: it holds 372,093 page views from 32
-- distinct visitor-days, which is this machine's own test traffic, and 6 test orders.

.mode column
.headers on
SELECT '== visitors by section and language, last 30 days ==' AS report;
SELECT CASE
  WHEN path LIKE '/horoscope%' OR path LIKE '/hi/rashifal%' OR path LIKE '/mr/rashi-bhavishya%' THEN 'rashifal'
  WHEN path LIKE '%sade-sati%' OR path LIKE '%shani%' THEN 'sade-sati'
  WHEN path LIKE '%matching%' OR path LIKE '%milan%' OR path LIKE '%melapak%' THEN 'matching'
  WHEN path LIKE '%mangal%' THEN 'mangal-dosha'
  WHEN path LIKE '%kundali%' OR path LIKE '%kundli%' OR path LIKE '%birth-chart%' THEN 'kundali'
  WHEN path LIKE '%mantra%' OR path LIKE '%stotram%' THEN 'mantra'
  WHEN path LIKE '%muhurat%' OR path LIKE '%muhurta%' OR path LIKE '%panchang%' THEN 'panchang'
  WHEN path LIKE '%blog%' OR path LIKE '%lekh%' THEN 'blog'
  WHEN path IN ('/','/hi','/mr','/hi/','/mr/') THEN 'home'
  ELSE 'other' END AS section,
  lang, COUNT(DISTINCT visitor) AS visitors, COUNT(*) AS views
FROM site_visits
WHERE day >= date('now','-30 day') AND IFNULL(is_admin,0)=0 AND IFNULL(suspect,0)=0
GROUP BY section, lang ORDER BY visitors DESC LIMIT 30;

SELECT '== the twenty pages with the most visitors, last 30 days ==' AS report;
SELECT path, lang, COUNT(DISTINCT visitor) AS visitors
FROM site_visits
WHERE day >= date('now','-30 day') AND IFNULL(is_admin,0)=0 AND IFNULL(suspect,0)=0
GROUP BY path, lang ORDER BY visitors DESC LIMIT 20;

SELECT '== where they come from, last 30 days ==' AS report;
SELECT IFNULL(source,'(none)') AS source, COUNT(DISTINCT visitor) AS visitors
FROM site_visits
WHERE day >= date('now','-30 day') AND IFNULL(is_admin,0)=0 AND IFNULL(suspect,0)=0
GROUP BY source ORDER BY visitors DESC LIMIT 12;

SELECT '== tool use, last 30 days ==' AS report;
SELECT feature, action, COUNT(*) AS n, SUM(IFNULL(ok,0)) AS ok
FROM site_events
WHERE day >= date('now','-30 day') AND IFNULL(is_admin,0)=0 AND IFNULL(internal,0)=0
GROUP BY feature, action ORDER BY n DESC LIMIT 25;

SELECT '== paid orders, last 90 days ==' AS report;
SELECT product, language, COUNT(*) AS orders,
       SUM(amount_paise)/100.0 AS revenue_inr, AVG(amount_paise)/100.0 AS aov_inr
FROM orders
WHERE status='paid' AND IFNULL(internal,0)=0
  AND created_at >= strftime('%s', date('now','-90 day'))
GROUP BY product, language ORDER BY orders DESC;

SELECT '== the whole funnel in one row, last 30 days ==' AS report;
SELECT
 (SELECT COUNT(DISTINCT visitor) FROM site_visits
   WHERE day>=date('now','-30 day') AND IFNULL(is_admin,0)=0 AND IFNULL(suspect,0)=0) AS visitors,
 (SELECT COUNT(DISTINCT visitor) FROM site_visits
   WHERE day>=date('now','-30 day') AND IFNULL(is_admin,0)=0 AND IFNULL(suspect,0)=0
     AND (path LIKE '%sade-sati%' OR path LIKE '%matching%' OR path LIKE '%milan%'
          OR path LIKE '%mangal%' OR path LIKE '%kundali%' OR path LIKE '%kundli%')) AS tool_visitors,
 (SELECT COUNT(*) FROM orders WHERE IFNULL(internal,0)=0
    AND created_at>=strftime('%s', date('now','-30 day'))) AS orders_started,
 (SELECT COUNT(*) FROM orders WHERE status='paid' AND IFNULL(internal,0)=0
    AND created_at>=strftime('%s', date('now','-30 day'))) AS orders_paid;
