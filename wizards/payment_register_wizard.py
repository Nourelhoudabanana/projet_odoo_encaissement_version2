from odoo import models, fields, api, _
from odoo.exceptions import UserError

class PaymentRegisterWizard(models.TransientModel):
    _name = 'payment.register.wizard'
    _description = "Wizard d'enregistrement de paiement"

    invoice_ids = fields.Many2many('account.move', string="Factures", required=True)
    amount = fields.Float(string="Montant à payer", required=True)
    payment_method = fields.Selection([
        ('cash', 'Espèces'),
        ('check', 'Chèque'),
        ('bank', 'Virement Bancaire'),
    ], string="Mode de paiement", required=True)
    payment_date = fields.Date(string="Date de paiement", default=fields.Date.today, required=True)
    check_number = fields.Char(string="Numéro de chèque")
    bank_reference = fields.Char(string="Référence bancaire")
    description = fields.Char(string="Description")
    
    @api.onchange('invoice_ids')
    def _onchange_invoice_ids(self):
        if self.invoice_ids:
            total = sum(self.invoice_ids.mapped('remaining_amount'))
            self.amount = total
    
    def action_register_payment(self):
        if self.amount <= 0:
            raise UserError(_("Le montant doit être supérieur à 0"))
        
        total_due = sum(self.invoice_ids.mapped('remaining_amount'))
        if self.amount > total_due:
            raise UserError(_("Le montant du paiement dépasse le total dû"))
        
        payment_vals = {
            'name': self.description or f"Paiement - {self.payment_date}",
            'partner_id': self.invoice_ids[0].partner_id.id if self.invoice_ids else False,
            'amount': self.amount,
            'date': self.payment_date,
            'payment_method': self.payment_method,
            'invoice_ids': [(6, 0, self.invoice_ids.ids)],
            'state': 'confirmed',
        }
        
        if self.payment_method == 'check' and self.check_number:
            payment_vals['check_number'] = self.check_number
        elif self.payment_method == 'bank' and self.bank_reference:
            payment_vals['bank_reference'] = self.bank_reference
        
        payment = self.env['encaissement.payment'].create(payment_vals)
        
        return {
            'type': 'ir.actions.act_window',
            'name': 'Paiement créé',
            'res_model': 'encaissement.payment',
            'res_id': payment.id,
            'view_mode': 'form',
            'target': 'current',
        }