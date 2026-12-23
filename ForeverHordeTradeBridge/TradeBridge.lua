ForeverHordeTradeBridgeDB = ForeverHordeTradeBridgeDB or { version = 1, records = {}, seen = {} }
local DB = ForeverHordeTradeBridgeDB
DB.records = DB.records or {}
DB.seen = DB.seen or {}

local function safe(s)
    s = tostring(s or "Unknown item")
    s = s:gsub("[|\r\n]", " "):gsub("%s+", " ")
    return s
end

local function record(side, item, quantity, total, fingerprint)
    if not item or item == "" then return end
    quantity = tonumber(quantity) or 1
    total = tonumber(total) or 0
    local key = tostring(fingerprint or "")
    if key == "" or DB.seen[key] then return end
    DB.seen[key] = true
    DB.records[#DB.records + 1] = table.concat({"v1", side, tostring(time()), tostring(quantity), tostring(math.floor(total)), safe(item)}, "|")
end

local function scanInbox()
    if not GetInboxNumItems or not GetInboxInvoiceInfo then return end
    local shown = GetInboxNumItems()
    for i = 1, shown do
        local invoiceType, itemName, playerName, bid, buyout, deposit, consignment, moneyDelay, eta, quantity, itemID = GetInboxInvoiceInfo(i)
        if invoiceType == "seller" or invoiceType == "buyer" then
            local sender, subject, money, COD, daysLeft = GetInboxHeaderInfo(i)
            local side = invoiceType == "seller" and "Sell" or "Buy"
            local amount = invoiceType == "seller" and (money or 0) or (bid or buyout or 0)
            local fingerprint = table.concat({side, tostring(sender), tostring(subject), tostring(daysLeft), tostring(itemID), tostring(itemName), tostring(quantity), tostring(amount)}, "~")
            record(side, itemName, quantity, amount, fingerprint)
        end
    end
end

local f = CreateFrame("Frame")
f:RegisterEvent("MAIL_SHOW")
f:RegisterEvent("MAIL_INBOX_UPDATE")
f:RegisterEvent("PLAYER_LOGIN")
f:SetScript("OnEvent", function(_, event)
    if event == "MAIL_SHOW" or event == "MAIL_INBOX_UPDATE" then
        C_Timer.After(0.5, scanInbox)
    end
end)

SLASH_FHTB1 = "/fhtb"
SlashCmdList.FHTB = function()
    scanInbox()
    DEFAULT_CHAT_FRAME:AddMessage("Forever Horde Trade Bridge: checked auction receipts in the open mailbox. Trade data saves when WoW saves its SavedVariables (normally on logout).")
end
