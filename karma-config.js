/* Release preparation build; NOT a production or payment-enabled build. */
window.KARMA_BUILD_VERSION="1.1.0-rc2";
/* Full server build: same-origin cookie authentication; demo wallet grants disabled. */
window.KARMA_SERVER_URL=location.origin;
window.KARMA_ACCOUNTS_HOSTED=true;
window.KARMA_LOCAL_PREVIEW=false;
// Separate guest-device case progress; cannot credit authenticated accounts.
window.KARMA_GUEST_CASES=true;

// Optional verified Facebook page URL; empty uses a clearly labelled Facebook page search.
window.KARMA_HOUSE_AD_FACEBOOK_URL="https://www.facebook.com/share/1AA9zMPkwm/?mibextid=wwXIfr";
