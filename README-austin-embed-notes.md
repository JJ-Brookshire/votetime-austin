# VoteTime.org Austin page files

Built for a new Austin page on VoteTime.org (GoDaddy Website Builder HTML / Custom Code section). Nothing in this folder has been published.

## What to deploy, in order

1. **WordPress plugin (required first)**  
   Upload `/workspace/vote_time_calendar/ellis-county-events-1.2.0.zip` on EllisCountyTexas.com:  
   **Plugins → Add New → Upload Plugin**, choose the zip.  
   WordPress should recognize this as an update to Ellis County Events and offer to **replace the current plugin**. Use that (or deactivate and delete 1.1.1 first, then upload 1.2.0). The plugin folder name is unchanged. Afterward, confirm the plugin list shows **Ellis County Events 1.2.0** and that it is active.

   This keeps the existing Events shortcode and `/wp-json/ellis-county-events/v1/events` and `/vote-time-events` routes, including the State Government categorizer from 1.1.1, and adds:

   `https://elliscountytexas.com/wp-json/ellis-county-events/v1/tlo-feeds`

   That endpoint fetches the 10 allowlisted Texas Legislature Online RSS feeds server-side, caches them for about 30 minutes, and serves the last good copy if a fetch fails. CORS is `Access-Control-Allow-Origin: *`, same as the Vote Time events endpoint.

2. **Austin page embed**  
   After the plugin is live, create the Austin page on VoteTime.org and paste **`austin-embed-escaped.txt`** (not the `.html` file) into an HTML section: **Add Section → Files & Web → HTML**.  
   Recommended **Forced Height: 1800px**. Use 2200–2600px if cards are clipped during a busy legislative day. Never set Forced Height to 0.

   The escaped file is the paste-safe copy (non-ASCII would be turned into HTML entities / `\uXXXX` in JS). This version is all ASCII, so it matches `austin-embed.html`.

   Until the plugin is uploaded, the embed still draws the ten cards and shows **View feed** links to each RSS URL (it degrades gracefully on a 404).

## Character counts

- `austin-embed.html` / `austin-embed-escaped.txt`: 9,785 characters  
- VoteTime Events embed (for comparison, near GoDaddy's custom-code limit): 50,614 / 50,689 characters
