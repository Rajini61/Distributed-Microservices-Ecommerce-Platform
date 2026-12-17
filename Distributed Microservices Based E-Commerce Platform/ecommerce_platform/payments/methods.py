"""Payment method catalogue shared by the checkout view and templates."""

# value      -> value posted by the checkout form
# label      -> name shown to the customer
# icon       -> material symbol used for the option card
# type       -> value stored in Payment.payment_type
# gateway    -> True when the payment needs the online gateway
PAYMENT_METHODS = [
    {
        'value': 'cod',
        'label': 'Cash on Delivery',
        'icon': 'local_shipping',
        'description': 'Pay when your product is delivered. No online payment required.',
        'type': 'COD',
        'gateway': False,
        'tags': ['No advance payment', 'Payment stays pending until collected'],
    },
    {
        'value': 'upi',
        'label': 'UPI',
        'icon': 'smartphone',
        'description': 'Google Pay, PhonePe, Paytm or any other UPI app.',
        'type': 'UPI',
        'gateway': True,
        'tags': ['Google Pay', 'PhonePe', 'Paytm', 'Any UPI app'],
    },
    {
        'value': 'credit_card',
        'label': 'Credit Card',
        'icon': 'credit_card',
        'description': 'Visa, Mastercard, RuPay and American Express.',
        'type': 'Card',
        'gateway': True,
        'tags': ['Visa', 'Mastercard', 'RuPay', 'Amex'],
    },
    {
        'value': 'debit_card',
        'label': 'Debit Card',
        'icon': 'credit_card',
        'description': 'Pay using the debit card of your bank account.',
        'type': 'Debit Card',
        'gateway': True,
        'tags': ['All major banks', 'Secured by the gateway'],
    },
    {
        'value': 'netbanking',
        'label': 'Net Banking',
        'icon': 'account_balance',
        'description': 'Pay straight from your bank account.',
        'type': 'Net Banking',
        'gateway': True,
        'tags': ['50+ banks', 'Redirected to your bank'],
    },
    {
        'value': 'wallet',
        'label': 'Wallet',
        'icon': 'account_balance_wallet',
        'description': 'Paytm Wallet, Amazon Pay, PhonePe Wallet and more.',
        'type': 'Wallet',
        'gateway': True,
        'tags': ['Paytm', 'Amazon Pay', 'PhonePe', 'Freecharge'],
    },
]

UPI_APPS = [
    'Google Pay',
    'PhonePe',
    'Paytm',
    'Other UPI apps',
]

BANKS = [
    'State Bank of India (SBI)',
    'HDFC Bank',
    'ICICI Bank',
    'Axis Bank',
    'Kotak Mahindra Bank',
    'Bank of Baroda',
    'Canara Bank',
    'Punjab National Bank',
    'IndusInd Bank',
    'Yes Bank',
]

WALLETS = [
    'Paytm Wallet',
    'Amazon Pay',
    'PhonePe Wallet',
    'Freecharge',
    'AirTel Money',
]


def get_method(value):
    """Return the payment method definition for a posted value."""
    for method in PAYMENT_METHODS:
        if method['value'] == value:
            return method
    return None


def method_label(value):
    method = get_method(value)
    return method['label'] if method else 'Cash on Delivery'
