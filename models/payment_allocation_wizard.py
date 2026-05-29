from odoo import models, fields, api, _

class PaymentAllocationWizard(models.TransientModel):
    _name = 'payment.allocation.wizard'
    _description = "Wizard d'allocation de paiement sur plusieurs factures"

    payment_id = fields.Many2one('encaissement.payment', string="Paiement", required=True)
    total_amount = fields.Float(string="Montant total", related='payment_id.remaining_to_allocate')
    
    line_ids = fields.One2many('payment.allocation.wizard.line', 'wizard_id', string="Lignes d'allocation")
    
    @api.onchange('payment_id')
    def _onchange_payment_id(self):
        if self.payment_id and self.payment_id.partner_id:
            # Récupérer les factures impayées ou partiellement payées du client
            invoices = self.env['account.move'].search([
                ('move_type', '=', 'out_invoice'),
                ('partner_id', '=', self.payment_id.partner_id.id),
                ('payment_state_display', 'in', ['not_paid', 'partial']),
                ('remaining_amount', '>', 0)
            ], order='invoice_date_due asc')
            
            lines = []
            for invoice in invoices:
                lines.append((0, 0, {
                    'invoice_id': invoice.id,
                    'invoice_number': invoice.name,
                    'due_date': invoice.invoice_date_due,
                    'remaining_amount': invoice.remaining_amount,
                    'allocated_amount': 0,
                }))
            self.line_ids = lines
    
    def action_confirm_allocation(self):
        """Valide l'allocation et crée les allocations"""
        total_allocated = sum(self.line_ids.mapped('allocated_amount'))
        
        if abs(total_allocated - self.total_amount) > 0.01:
            raise UserError(_("Le total alloué ({:.2f}) doit être égal au montant du paiement ({:.2f})".format(
                total_allocated, self.total_amount)))
        
        # Supprimer les anciennes allocations
        self.payment_id.payment_allocations.unlink()
        
        # Créer les nouvelles allocations
        for line in self.line_ids:
            if line.allocated_amount > 0:
                self.env['payment.allocation'].create({
                    'payment_id': self.payment_id.id,
                    'invoice_id': line.invoice_id.id,
                    'allocated_amount': line.allocated_amount,
                })
        
        # Mettre à jour les factures liées
        invoice_ids = self.line_ids.filtered(lambda l: l.allocated_amount > 0).mapped('invoice_id').ids
        self.payment_id.write({'invoice_ids': [(6, 0, invoice_ids)]})
        
        return {'type': 'ir.actions.act_window', 'close': True}


class PaymentAllocationWizardLine(models.TransientModel):
    _name = 'payment.allocation.wizard.line'
    _description = "Ligne d'allocation"
    
    wizard_id = fields.Many2one('payment.allocation.wizard', string="Wizard", required=True)
    invoice_id = fields.Many2one('account.move', string="Facture", required=True)
    invoice_number = fields.Char(string="N° Facture", related='invoice_id.name')
    due_date = fields.Date(string="Échéance", related='invoice_id.invoice_date_due')
    remaining_amount = fields.Float(string="Reste à payer", related='invoice_id.remaining_amount')
    allocated_amount = fields.Float(string="Montant alloué", required=True)
    
    @api.onchange('allocated_amount')
    def _onchange_allocated_amount(self):
        if self.allocated_amount > self.remaining_amount:
            self.allocated_amount = self.remaining_amount
        if self.allocated_amount < 0:
            self.allocated_amount = 0