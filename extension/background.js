// background.js - Service Worker for extension coordination

// chrome.sidePanel
//   .setPanelBehavior({ openPanelOnActionIconClick: true })
//   .catch((error) => console.error(error));

// Use chrome.storage.local to persist ticker data across service worker restarts
function saveTickerData(data) {
    chrome.storage.local.set({ latestTicker: data });
}

function getTickerData(callback) {
    chrome.storage.local.get("latestTicker", (result) => {
        callback(result.latestTicker || null);
    });
}

// Listen for messages from content.js and relay to sidepanel
chrome.runtime.onMessage.addListener((request, sender, sendResponse) => {
    if (request.type === "TICKER_UPDATE" || request.type === "OPTION_CHAIN_UPDATE") {
        console.log(`[Background] Received ${request.type}:`, request.payload);
        saveTickerData(request.payload);
        
        // Pass the message to the Side Panel if it's open
         chrome.runtime.sendMessage({
             type: "UPDATE_SIDEPANEL_TICKER",
             payload: request.payload
         }).catch(() => {
             // Catch error if side panel is not open to avoid console spam
             console.log("[Background] Side panel not active to receive ticker update.");
         });
    } else if (request.type === "REQUEST_LATEST_TICKER") {
        // Async response: must return true to keep sendResponse alive
        getTickerData((data) => {
            sendResponse(data);
        });
        return true; // Required for async sendResponse
    }
});
