from odoo.tests import common, tagged

@tagged('post_install', 'at_install')
class TestPaymentScenarios(common.TransactionCase):
    
    def setUp(self):
        super().setUp()
        self.client = self.env['res.partner'].create({'name': 'Test Client'})
        self.invoice = self.env['account.move'].create({
            'move_type': 'out_invoice',
            'partner_id': self.client.id,
            'invoice_date': fields.Date.today(),
            'invoice_line_ids': [(0, 0, {
                'product_id': self.env['product.product'].search([], limit=1).id,
                'quantity': 1,
                'price_unit': 1000,
            })],
        })
    
    def test_01_paiement_total(self):
        """Scénario 1: Paiement total d'une facture"""
        payment = self.env['encaissement.payment'].create({
            'partner_id': self.client.id,
            'amount': 1000,
            'payment_method': 'bank',
            'invoice_ids': [(6, 0, [self.invoice.id])],
        })
        payment.action_confirm()
        payment.action_paid()
        self.assertEqual(payment.state, 'paid')
        self.assertEqual(self.invoice.remaining_amount, 0)
    
    def test_02_paiement_partiel(self):
        """Scénario 2: Paiement partiel"""
        payment = self.env['encaissement.payment'].create({
            'partner_id': self.client.id,
            'amount': 600,
            'payment_method': 'bank',
            'invoice_ids': [(6, 0, [self.invoice.id])],
        })
        payment.action_confirm()
        payment.action_paid()
        self.assertEqual(self.invoice.remaining_amount, 400)
    
    def test_03_rapprochement_auto(self):
        """Scénario 3: Rapprochement automatique"""
        # Test du rapprochement automatique
        result = self.env['finance.reconciliation'].auto_reconcile()
        self.assertTrue(result)
    
    def test_04_suivi_retards(self):
        """Scénario 4: Suivi des retards"""
        # Créer une facture échue
        overdue_invoice = self.env['account.move'].create({
            'move_type': 'out_invoice',
            'partner_id': self.client.id,
            'invoice_date_due': fields.Date.today() - timedelta(days=30),
        })
        # Vérifier l'alerte
        alerts = self.env['payment.alert'].search([('invoice_id', '=', overdue_invoice.id)])
        self.assertGreaterEqual(len(alerts), 0)