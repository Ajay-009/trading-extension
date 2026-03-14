// content.js - Injected into groww.in to scrape active ticker data

let currentTicker = "";
let currentPrice = 0.0;

function scrapeTickerData() {
    let ticker = null;
    let price = null;

    // Detect page type and extract accordingly
    const url = window.location.href;

    // === NIFTY / BANKNIFTY / Stocks Index Pages ===
    // URL pattern: groww.in/indices/nifty or groww.in/charts/indices/nifty
    if (url.includes('/indices/') || url.includes('/charts/indices/') || url.includes('/charts/stocks/')) {
        
        // 1. Strict URL-based ticker identification (Highest Priority)
        if (url.includes('bank-nifty') || url.includes('banknifty')) {
            ticker = 'BANKNIFTY';
        } else if (url.includes('nifty')) {
            ticker = 'NIFTY 50';
        } else if (url.includes('sensex')) {
            ticker = 'SENSEX';
        }

        // 2. Strict DOM-based ticker identification (Fallback to H1)
        if (!ticker) {
            let h1 = document.querySelector('h1');
            if (h1 && h1.innerText.trim().length > 0) {
                let text = h1.innerText.trim();
                if (text.length < 40 && !text.includes('@')) { // Avoid emails
                    ticker = text;
                }
            }
        }

        // Extract price for Indices
        if (ticker) {
            let bodyText = document.body.innerText;
            // Match "C" followed by price on chart OHLC bar (for charts)
            let closeMatch = bodyText.match(/C([\d,]+\.\d{2})/);
            if (closeMatch) {
                price = parseFloat(closeMatch[1].replace(/,/g, ''));
            }
            // Look for large LTP-style price prefixed with ₹
            if (!price) {
                let priceMatch = bodyText.match(/₹\s*([\d,]{2,}\.\d{2})/); // Require at least 2 digits before decimal
                if (priceMatch) {
                    let parsed = parseFloat(priceMatch[1].replace(/,/g, ''));
                    if (parsed > 10000 && (ticker.includes('NIFTY') || ticker.includes('SENSEX'))) {
                        price = parsed;
                    } else if (!ticker.includes('NIFTY') && !ticker.includes('SENSEX') && parsed > 50) {
                        price = parsed;
                    }
                }
            }
            // Aggressive fallback for indices: look for standalone massive numbers
            if (!price) {
                let candidates = document.querySelectorAll("span, div");
                for (let el of candidates) {
                    if (el.children.length > 0) continue;
                    let text = el.textContent.replace(/\u00A0/g, ' ').trim();
                    if (/^[\d,]+\.\d{2}$/.test(text)) {
                        let parsed = parseFloat(text.replace(/,/g, ''));
                        // If it's an index, require a massive number to avoid picking up option premiums or wallet balances
                        if (ticker.includes('NIFTY') || ticker.includes('SENSEX')) {
                            if (parsed > 15000) { price = parsed; break; }
                        } else {
                            if (parsed > 50) { price = parsed; break; }
                        }
                    }
                }
            }
        }
    }

    // === Regular Stock Pages ===
    // URL pattern: groww.in/stocks/reliance-industries-ltd 
    if (!ticker) {
        let tickerElement = document.querySelector("h1");
        if (tickerElement && tickerElement.innerText.trim().length > 0) {
            let textContent = tickerElement.innerText.trim();
            if (textContent.length < 60 && 
                !textContent.includes("Explore") && 
                !textContent.includes("Dashboard") &&
                !textContent.includes("Mutual Funds") &&
                !textContent.includes("Watchlist") &&
                !textContent.includes("Search")) {
                ticker = textContent;
            }
        }

        if (ticker && !price) {
            // Strategy 1: ₹ prefixed price
            let candidates = document.querySelectorAll("span, div, p");
            for (let el of candidates) {
                if (el.children.length > 0) continue;
                let text = el.textContent.replace(/\u00A0/g, ' ').trim();
                if (/^₹[\s]*[\d,]+(\.\d{1,2})?$/.test(text)) {
                    let priceText = text.replace(/[^0-9.]/g, '');
                    let parsed = parseFloat(priceText);
                    if (parsed > 0) { price = parsed; break; }
                }
            }
            // Strategy 2: standalone price number
            if (!price) {
                let candidates2 = document.querySelectorAll("span, div");
                for (let el of candidates2) {
                    if (el.children.length > 0) continue;
                    let text = el.textContent.trim();
                    if (/^[\d,]+\.\d{2}$/.test(text)) {
                        let parsed = parseFloat(text.replace(/,/g, ''));
                        if (parsed > 1) { price = parsed; break; }
                    }
                }
            }
        }
    }

    // === F&O Option Chain Pages ===
    // URL: groww.in/fno/indices/nifty or groww.in/.../option-chain
    if (url.includes('option-chain') || url.includes('/fno/')) {
        let isChainPage = document.querySelector('table'); // Option Chain always has a massive table
        
        if (isChainPage) {
            // Determine Symbol from header or URL
            let h1 = document.querySelector("h1");
            if (h1) ticker = h1.innerText.trim();
            else if (url.includes('nifty')) ticker = 'NIFTY 50';
            else if (url.includes('banknifty')) ticker = 'BANKNIFTY';
            
            // Look for Spot Price (usually displayed above or near the table)
            let spotPrice = 0;
            let spotEl = document.querySelector('[class*="spotPrice"], [class*="underlyingPrice"]');
            if (spotEl) {
                let text = spotEl.textContent.replace(/[^0-9.]/g, '');
                spotPrice = parseFloat(text);
            }
            if (spotPrice > 0) price = spotPrice; // Assign to main price
            
            // Extract Option Chain Data from Table
            let totalCeOi = 0;
            let totalPeOi = 0;
            let maxCeOi = { strike: 0, oi: 0 };
            let maxPeOi = { strike: 0, oi: 0 };
            let rowCount = 0;

            let rows = document.querySelectorAll('table tbody tr');
            for (let row of rows) {
                let cells = row.querySelectorAll('td');
                // Standard Option Chain: Call OI | Call LTP | STRIKE | Put LTP | Put OI
                if (cells.length >= 5) {
                    try {
                        let ceOiText = cells[0].innerText.replace(/,/g, '').trim(); // Assume leftmost is CE OI
                        let strikeText = cells[Math.floor(cells.length/2)].innerText.replace(/,/g, '').trim(); // Middle is Strike
                        let peOiText = cells[cells.length-1].innerText.replace(/,/g, '').trim(); // Rightmost is PE OI
                        
                        let ceOi = parseFloat(ceOiText) || 0;
                        let peOi = parseFloat(peOiText) || 0;
                        let strike = parseFloat(strikeText) || 0;
                        
                        if (strike > 0) {
                            totalCeOi += ceOi;
                            totalPeOi += peOi;
                            
                            if (ceOi > maxCeOi.oi) maxCeOi = { strike, oi: ceOi };
                            if (peOi > maxPeOi.oi) maxPeOi = { strike, oi: peOi };
                            rowCount++;
                        }
                    } catch (e) {
                         // Skip unparseable rows
                    }
                }
            }

            // If we successfully scraped the chain, dispatch the rich smart money payload
            if (ticker && rowCount > 5) { // Ensure we got a decent chunk of the chain
                let pcr = totalCeOi > 0 ? (totalPeOi / totalCeOi).toFixed(2) : 1;
                
                console.log(`[F&O Expert] Opt Chain Scraped -> ${ticker} (Spot: ${price}) | PCR: ${pcr}`);
                console.log(`[F&O Expert] Max CE OI (Resistance): ${maxCeOi.strike} | Max PE OI (Support): ${maxPeOi.strike}`);
                
                chrome.runtime.sendMessage({
                    type: "OPTION_CHAIN_UPDATE",
                    payload: { 
                        symbol: ticker, 
                        spot_price: price,
                        pcr: parseFloat(pcr),
                        total_ce_oi: totalCeOi,
                        total_pe_oi: totalPeOi,
                        max_ce_oi_strike: maxCeOi.strike,
                        max_pe_oi_strike: maxPeOi.strike,
                        timestamp: Date.now() 
                    }
                });
                
                currentTicker = ticker;
                currentPrice = price;
                return; // Exit early to avoid sending the duplicate TICKER_UPDATE below
            }
        }
    }

    // === Individual F&O Contract Pages (Fallback) ===
    if (!ticker && (url.includes('/derivatives/') || url.includes('/fno/'))) {
        let h1 = document.querySelector("h1");
        if (h1) {
            ticker = h1.innerText.trim();
            // Look for LTP
            let candidates = document.querySelectorAll("span, div");
            for (let el of candidates) {
                if (el.children.length > 0) continue;
                let text = el.textContent.replace(/\u00A0/g, ' ').trim();
                if (/^₹[\s]*[\d,]+(\.\d{1,2})?$/.test(text)) {
                    price = parseFloat(text.replace(/[^0-9.]/g, ''));
                    if (price > 0) break;
                }
            }
        }
    }

    // Send update
    if (ticker && price !== null && price > 0) {
        if (ticker !== currentTicker || price !== currentPrice) {
            currentTicker = ticker;
            currentPrice = price;
            console.log(`[F&O Expert] Scraped -> ${ticker}: ₹${price}`);
            chrome.runtime.sendMessage({
                type: "TICKER_UPDATE",
                payload: { symbol: ticker, ltp: price, timestamp: Date.now() }
            });
        }
    } else if (currentTicker !== "") {
        currentTicker = "";
        currentPrice = 0.0;
        chrome.runtime.sendMessage({
            type: "TICKER_UPDATE",
            payload: { symbol: null, ltp: null, timestamp: Date.now() }
        });
    }
}

function startScraping() {
    console.log("[F&O Expert] DOM scraping active on:", window.location.href);
    
    // Immediate scan
    scrapeTickerData();

    // MutationObserver for live updates
    const observer = new MutationObserver(() => scrapeTickerData());
    observer.observe(document.body, { childList: true, subtree: true, characterData: true });

    // Polling fallback every 2 seconds
    setInterval(scrapeTickerData, 2000);
}

if (document.readyState === 'complete') {
    startScraping();
} else {
    window.addEventListener('load', () => setTimeout(startScraping, 1500));
}
