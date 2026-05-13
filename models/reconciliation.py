from odoo import models, fields, api, _
from odoo.exceptions import UserError, ValidationError

class PaymentReconciliation(models.Model):
    _name = 'finance.reconciliation'
    _description = 'Rapprochement des paiements'
    _rec_name = 'name'
    _order = 'date desc'

    name = fields.Char(string="Référence", default=_("Nouveau"), required=True)
    date = fields.Date(string="Date", default=fields.Date.today, required=True)
    
    encaissement_id = fields.Many2one('encaissement.payment', string="Paiement Client")
    supplier_payment_id = fields.Many2one('supplier.payment', string="Paiement Fournisseur")
    invoice_id = fields.Many2one('account.move', string="Facture")
    
    reconciled_amount = fields.Float(string="Montant Rapproché", required=True)
    
    state = fields.Selection([
        ('draft', 'Brouillon'),
        ('reconciled', 'Rapproché'),
        ('cancelled', 'Annulé'),
    ], string="État", default='draft', required=True)
    
    user_id = fields.Many2one('res.users', string="Utilisateur", default=lambda self: self.env.user)
    
    @api.constrains('reconciled_amount')
    def _check_amount(self):
        for rec in self:
            if rec.reconciled_amount <= 0:
                raise ValidationError(_("Le montant rapproché doit être supérieur à 0"))
    
    def action_reconcile(self):
        for rec in self:
            if rec.encaissement_id:
                # Rapprochement avec paiement client
                rec._reconcile_customer_payment()
            elif rec.supplier_payment_id:
                # Rapprochement avec paiement fournisseur
                rec._reconcile_supplier_payment()
            rec.state = 'reconciled'
    
    def _reconcile_customer_payment(self):
        """Effectue le rapprochement d'un paiement client avec une facture"""
        payment = self.encaissement_id
        invoice = self.invoice_id
        
        if not invoice:
            raise UserError(_("Veuillez sélectionner une facture pour ce rapprochement"))
        
        if payment.state not in ['confirmed', 'paid']:
            raise UserError(_("Le paiement doit être au moins confirmé pour être rapproché"))
        
        # Calcul du montant restant sur le paiement
        amount_used = sum(self.search([('encaissement_id', '=', payment.id), ('state', '=', 'reconciled')]).mapped('reconciled_amount'))
        remaining_payment = payment.amount - amount_used
        
        if self.reconciled_amount > remaining_payment:
            raise UserError(_("Le montant rapproché dépasse le montant restant du paiement"))
        
        # Lier le paiement à la facture si ce n'est pas déjà fait
        if payment and invoice not in payment.invoice_ids:
            payment.write({'invoice_ids': [(4, invoice.id)]})
        
        # Mettre à jour le montant payé sur la facture
        invoice.write({
            'paid_amount': invoice.paid_amount + self.reconciled_amount,
        })
    
    def _reconcile_supplier_payment(self):
        """Effectue le rapprochement d'un paiement fournisseur avec une facture"""
        payment = self.supplier_payment_id
        invoice = self.invoice_id
        
        if not invoice:
            raise UserError(_("Veuillez sélectionner une facture pour ce rapprochement"))
        
        if payment.state not in ['confirmed', 'paid']:
            raise UserError(_("Le paiement doit être au moins confirmé pour être rapproché"))
        
        # Lier la facture au paiement
        if payment and invoice != payment.invoice_id:
            payment.write({'invoice_id': invoice.id})
        
        # Mettre à jour le montant payé sur la facture
        invoice.write({
            'paid_amount': invoice.paid_amount + self.reconciled_amount,
        })
    
    def action_cancel(self):
        self.state = 'cancelled'
    
    @api.model
    def auto_reconcile(self):
        """Rapprochement automatique des paiements avec les factures"""
        # Chercher les paiements clients non rapprochés
        unreconciled_payments = self.env['encaissement.payment'].search([
            ('state', 'in', ['confirmed', 'paid'])
        ])
        
        for payment in unreconciled_payments:
            # Calcul du montant déjà rapproché
            reconciled_amount = sum(self.search([
                ('encaissement_id', '=', payment.id),
                ('state', '=', 'reconciled')
            ]).mapped('reconciled_amount'))
            
            remaining = payment.amount - reconciled_amount
            
            if remaining > 0:
                # Chercher des factures impayées pour ce client
                invoices = self.env['account.move'].search([
                    ('move_type', '=', 'out_invoice'),
                    ('partner_id', '=', payment.partner_id.id),
                    ('payment_state', 'in', ['not_paid', 'partial']),
                    ('amount_residual', '>', 0)
                ], order='invoice_date_due asc')
                
                for invoice in invoices:
                    if remaining <= 0:
                        break
                    
                    to_reconcile = min(remaining, invoice.amount_residual)
                    
                    # Créer un rapprochement automatique
                    self.create({
                        'encaissement_id': payment.id,
                        'invoice_id': invoice.id,
                        'reconciled_amount': to_reconcile,
                        'state': 'reconciled'
                    })
                    
                    remaining -= to_reconcile
        
        return True