from odoo import models, fields, api, _
from odoo.exceptions import UserError

class MultiInvoicePaymentWizard(models.TransientModel):
    _name = 'multi.invoice.payment.wizard'
    _description = "Wizard pour paiement sur plusieurs factures"

    partner_id = fields.Many2one('res.partner', string="Client", required=True)
    invoice_ids = fields.Many2many('account.move', string="Factures à payer", 
                                   domain="[('move_type', '=', 'out_invoice'), ('payment_state', 'in', ['not_paid', 'partial']), ('partner_id', '=', partner_id)]")
    total_amount = fields.Float(string="Montant total dû", compute="_compute_total")
    payment_amount = fields.Float(string="Montant du paiement", required=True)
    payment_method = fields.Selection([
        ('cash', 'Espèces'),
        ('check', 'Chèque'),
        ('bank', 'Virement Bancaire'),
    ], string="Mode de paiement", required=True)
    allocation_method = fields.Selection([
        ('proportional', 'Proportionnel'),
        ('by_due_date', 'Par date d\'échéance'),
        ('manual', 'Manuel'),
    ], string="Méthode d'allocation", default='proportional')
    
    @api.depends('invoice_ids')
    def _compute_total(self):
        for rec in self:
            rec.total_amount = sum(rec.invoice_ids.mapped('amount_residual'))
    
    def action_create_payment(self):
        """Crée un paiement et l'alloue aux factures"""
        if self.payment_amount > self.total_amount:
            raise UserError(_("Le montant du paiement dépasse le total dû"))
        
        payment = self.env['encaissement.payment'].create({
            'name': f"Paiement multiple - {fields.Date.today()}",
            'partner_id': self.partner_id.id,
            'amount': self.payment_amount,
            'date': fields.Date.today(),
            'payment_method': self.payment_method,
            'state': 'confirmed',
        })
        
        # Allouer le paiement aux factures
        remaining = self.payment_amount
        
        if self.allocation_method == 'by_due_date':
            sorted_invoices = self.invoice_ids.sorted(key=lambda i: i.invoice_date_due or fields.Date.today())
        else:
            sorted_invoices = self.invoice_ids
        
        allocated_invoices = []
        for invoice in sorted_invoices:
            if remaining <= 0:
                break
            to_allocate = min(remaining, invoice.amount_residual)
            allocated_invoices.append(invoice.id)
            remaining -= to_allocate
        
        if allocated_invoices:
            payment.write({'invoice_ids': [(6, 0, allocated_invoices)]})
        
        return {
            'type': 'ir.actions.act_window',
            'name': 'Paiement créé',
            'res_model': 'encaissement.payment',
            'res_id': payment.id,
            'view_mode': 'form',
            'target': 'current',
        }