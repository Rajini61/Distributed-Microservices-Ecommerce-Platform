# Razorpay setup for ShopZen checkout

The storefront checkout supports Cash on Delivery out of the box. Online
payments (UPI, credit card, debit card, net banking and wallets) are handled by
Razorpay and stay disabled until the gateway credentials are provided.

## 1. Create the Razorpay account

1. Sign up at <https://razorpay.com> and complete KYC (business details, bank
   account, PAN).
2. Open **Settings → API Keys** and generate a **Test Key** (and later a
   **Live Key**).
3. Copy the **Key ID** (`rzp_test_...`) and the **Key Secret**.

The Key Secret is only shown once - store it somewhere safe.

## 2. Add the credentials to the environment

The project reads the credentials from environment variables, so nothing is
hardcoded in `settings.py`:

```powershell
# PowerShell (current session)
$env:RAZORPAY_KEY_ID = "rzp_test_xxxxxxxx"
$env:RAZORPAY_KEY_SECRET = "your_key_secret"

# permanent for the user
[System.Environment]::SetEnvironmentVariable("RAZORPAY_KEY_ID", "rzp_test_xxxxxxxx", "User")
[System.Environment]::SetEnvironmentVariable("RAZORPAY_KEY_SECRET", "your_key_secret", "User")
```

```bash
# macOS / Linux
export RAZORPAY_KEY_ID="rzp_test_xxxxxxxx"
export RAZORPAY_KEY_SECRET="your_key_secret"
```

Optional:

```bash
# which payment methods Razorpay should offer (comma separated)
export RAZORPAY_PAYMENT_METHODS="upi,card,netbanking,wallet"
```

Restart the development server after setting the variables:

```powershell
python manage.py runserver
```

## 3. What happens with and without the credentials

| Situation | Behaviour |
|---|---|
| Credentials set | UPI / cards / net banking / wallets are selectable and open the Razorpay checkout popup. |
| Credentials missing | A clear "development mode" notice is shown, the online options are disabled and Cash on Delivery keeps working. |

## 4. How the payment is verified

1. The checkout posts the order to the server.
2. The server creates the order (status `Pending`) and a `Payment` row
   (status `Pending`), then creates the payment order on Razorpay
   (`POST https://api.razorpay.com/v1/orders`).
3. The browser opens the Razorpay checkout popup.
4. After a successful payment the browser posts `razorpay_order_id`,
   `razorpay_payment_id` and `razorpay_signature` back to
   `/checkout/payment/verify/`.
5. The server verifies the signature with the documented HMAC-SHA256 check
   (`order_id|payment_id` signed with the key secret) and, when the gateway
   can be reached, also asks Razorpay for the payment status.
6. Only after that verification does the server set the payment to `Success`,
   move the order to `Processing` and send the confirmation emails.

A payment that cannot be verified is marked `Failed` and the order stays
`Pending` - the server never trusts a "payment successful" message coming from
the browser.

## 5. Data that is never stored

* Card numbers
* CVV codes
* UPI PINs

Only the payment method, the amount, the transaction id and the gateway order
id are written to the `payments` table.

## 6. Test cards (Razorpay test mode)

| Field | Value |
|---|---|
| Card number | `4111 1111 1111 1111` |
| Expiry | any future `MM/YY` |
| CVV | `123` |
| UPI | `success@razorpay` |

Successful test payments appear in the admin dashboard under
**Dashboard → Payments**.
