from odoo import models, fields, api, _
from odoo.exceptions import UserError, ValidationError

class SupplierPayment(models.Model):
    _name = 'supplier.payment'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = 'Supplier Payment (Décaissement)'
    _rec_name = 'reference'

    @api.model
    def create(self, vals):
        if vals.get('reference', _('New')) == _('New'):
            vals['reference'] = self.env['ir.sequence'].next_by_code('supplier.payment') or _('New')
        return super(SupplierPayment, self).create(vals)

    reference = fields.Char(string='Référence', default=_('New'), readonly=True, tracking=True)
    name = fields.Char(string='Description', tracking=True)
    partner_id = fields.Many2one('res.partner', required=True, tracking=True)
    amount = fields.Float(required=True, tracking=True)
    date = fields.Date(default=fields.Date.today, required=True, tracking=True)
    
    payment_method = fields.Selection([
        ('cash', 'Espèces'),
        ('check', 'Chèque'),
        ('bank', 'Virement Bancaire'),
    ], required=True, tracking=True, default='bank')
    
    check_number = fields.Char(string='Numéro de Chèque')
    bank_reference = fields.Char(string='Référence Bancaire')
    invoice_id = fields.Many2one('account.move', string='Facture Fournisseur')
    
    state = fields.Selection([
        ('draft', 'Brouillon'),
        ('confirmed', 'Confirmé'),
        ('paid', 'Payé'),
        ('cancel', 'Annulé'),
    ], default='draft', tracking=True)
    
    journal_id = fields.Many2one('account.journal', string='Journal')
    
    def action_confirm(self):
        self.state = 'confirmed'
    
    def action_paid(self):
        self.state = 'paid'
    
    def action_cancel(self):
        if self.state == 'paid':
            raise UserError(_("Impossible d'annuler un paiement déjà effectué"))
        self.state = 'cancel'