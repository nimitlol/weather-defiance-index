import { chromium } from "playwright";

const OUT = process.env.OUT || "C:/Users/nimit/AppData/Local/Temp";
const browser = await chromium.launch({ channel: "msedge", headless: true, args: ["--no-sandbox"] });
const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
const errors = [];
page.on("console", (m) => m.type() === "error" && errors.push(m.text()));

await page.goto("http://localhost:5173/", { waitUntil: "networkidle" });
await page.waitForSelector('button:has-text("AUTHENTICATE WITH GARMIN")', { timeout: 30000 });
await page.screenshot({ path: `${OUT}/atfield-1-login.png` });
console.log("login screen captured");

await page.click('button:has-text("AUTHENTICATE WITH GARMIN")');
await page.waitForSelector("input.wdi-range", { timeout: 30000 }); // baseline slider = dashboard
await page.waitForTimeout(1200); // let SVG gauge + animations settle
await page.screenshot({ path: `${OUT}/atfield-2-dashboard.png`, fullPage: true });
console.log("dashboard captured");

console.log("console errors:", errors.length ? errors : "none");
await browser.close();
