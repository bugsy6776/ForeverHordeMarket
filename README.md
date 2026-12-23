FOREVER HORDE MARKET

A Windows dashboard for WoW: Forever EU PvP Horde auction prices. It refreshes
public prices hourly, saves price snapshots locally, and can use fresh local
prices from a completed Forever Profiteer auction-house scan.

RUN THE APP
Double-click ForeverHordeMarket.exe. No Python install is required.
The .pyw and .bat files are included as readable source and an optional
development launcher. The app and its desktop icon use the included ForeverHordeMarket.ico branding.

APP UPDATES
Click Check for updates. The app checks the latest GitHub Release from
bugsy6776/ForeverHordeMarket and can download, verify (when GitHub publishes a
SHA-256 digest), and replace the running executable. That repository must exist
and be public for other players' apps to read updates without a token. New app versions publish automatically from the repository. Players only need to click Check for updates; no ZIP download or Git steps are needed.

The app downloads Umbral Market's public read-only market feed. Local market
snapshots are saved at %LOCALAPPDATA%\ForeverHordeMarket\history.json. To record
your actual trades, install the included ForeverHordeTradeBridge addon in
World of Warcraft\_forever_\Interface\AddOns, enable it, open your mailbox after
auction receipts arrive, then log out so WoW saves its SavedVariables file.
In the app, click Connect WoW trades and select
WTF\Account\<account>\SavedVariables\ForeverHordeTradeBridge.lua. The app checks
that file every 15 seconds and imports new receipts without duplicates. It reads
completed purchases and sales from auction-house mail; it cannot identify a
purchase/sale until its receipt reaches the mailbox and WoW saves addon data.

FOREVER PROFITEER LOCAL SCANS
If Forever Profiteer is installed in the normal WoW Forever folder, the app
automatically reads its account-wide SavedVariables file. To refresh the local
prices, open the Auction House, click Scan AH in Forever Profiteer, then type
/reload after the scan completes. WoW writes addon SavedVariables on reload or
logout; the app checks for the updated file every 15 seconds. Recent complete
Horde scans replace the online buyout snapshot for items in that scan. If a
scan is more than 24 hours old, the app falls back to the online snapshot.
If the game is installed elsewhere, choose More tools > Import Forever
Profiteer scan file and select ForeverProfiteer.lua.

Signals become more useful as the app collects hourly history. Sales/day is an
estimate; no signal guarantees that an item will sell. The Buy target uses the
lowest available reference from current market value, recent median history,
and TSM average sale, then subtracts the configured auction cut and deposit and
applies the target return you set. Configure available gold, per-item cap,
deposit, auction cut, target ROI, and minimum profit under Tools & settings.
The default target ROI is 20%; zero budget caps mean no cap is set.

SEARCH AND WORKSPACE
Use the category picker for all WoW item classes, including materials, weapons,
armor, consumables, bags, gems, trade goods, recipes, quest items, and more. The
type picker narrows into item subclasses; name, item ID, and type are searchable
together. Overview, Buy, Sell, Watchlist, and Trades keep the main workspaces
separate. Right-click or open Item details for buy-target inputs, data age,
confidence, demand, rough listed-supply coverage, and budget-based stock limits.

PROFIT TRACKING
Watchlist alerts can default to the recommended Buy target. Stock tracking saves
quantity and average cost so the sell planner can estimate after-fee proceeds.
Confirmed WoW auction receipts are imported by the existing trade bridge. The
trade page reports realized profit only for matched buy and sell quantities;
unmatched sales and unsold stock are not counted as realized profit. Demand and
sell-speed figures are estimates, and no target guarantees a sale or profit.
Manual trade entries are treated as gross prices and apply your configured AH
cut. WoW receipt sale amounts are used as recorded from the mailbox to avoid
subtracting the cut twice. Deposit costs are not included in realized P/L unless
they are reflected in the recorded receipt; the buy and sell planners use your
configured typical deposit.

Data by Umbral Market: https://umbralmarket.com/forever


