from odoo import models, fields, api, _

class CashFlow(models.Model):
    _name = "finance.cash.flow"
    _description = "Flux de Trésorerie"
    _rec_name = "date"
    _order = "date desc"

    date = fields.Date(string="Date", required=True)
    encaissement = fields.Float(string="Encaissements", default=0.0)
    decaissement = fields.Float(string="Décaissements", default=0.0)
    balance = fields.Float(string="Solde Cumulé", compute="_compute_balance", store=False)
    transaction_type = fields.Selection([
        ('encaissement', 'Encaissement'),
        ('decaissement', 'Décaissement'),
    ], string="Type")
    reference = fields.Char(string="Référence")
    partner_id = fields.Many2one('res.partner', string="Client/Fournisseur")

    @api.depends('encaissement', 'decaissement')
    def _compute_balance(self):
        """Calcule le solde cumulé"""
        running_balance = 0
        records = self.search([], order='date asc')
        for record in records:
            running_balance += record.encaissement - record.decaissement
            if record.id in self.ids:
                record.balance = running_balance
            elif not record.id:
                record.balance = running_balance

    @api.model
    def refresh_flow(self):
        """Rafraîchit le flux de trésorerie à partir des paiements"""
        # Supprimer les anciennes données
        self.search([]).unlink()
        
        # Ajouter les encaissements
        encaissements = self.env['encaissement.payment'].search([('state', '=', 'paid')])
        for enc in encaissements:
            self.create({
                'date': enc.date,
                'encaissement': enc.amount,
                'decaissement': 0,
                'transaction_type': 'encaissement',
                'reference': enc.reference,
                'partner_id': enc.partner_id.id,
            })
        
        # Ajouter les décaissements
        decaissements = self.env['supplier.payment'].search([('state', '=', 'paid')])
        for dec in decaissements:
            self.create({
                'date': dec.date,
                'encaissement': 0,
                'decaissement': dec.amount,
                'transaction_type': 'decaissement',
                'reference': dec.reference,
                'partner_id': dec.partner_id.id,
            })
        
        return True