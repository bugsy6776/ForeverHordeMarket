FOREVER HORDE MARKET

A polished Windows dashboard for WoW: Forever EU PvP Horde auction prices.
It refreshes hourly, saves price snapshots locally, and shows potential buys,
elevated-price sell candidates, demand, supply and trends.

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

Signals become more useful as the app collects hourly history. Sales/day is an
estimate; no signal guarantees that an item will sell. Estimated margins assume
resale at market value after the Horde Auction House's 5% cut and exclude deposits.

Data by Umbral Market: https://umbralmarket.com/forever


