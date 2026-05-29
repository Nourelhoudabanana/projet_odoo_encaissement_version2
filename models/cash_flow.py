from odoo import models, fields, api, _
from datetime import date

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
    payment_id = fields.Integer(string="ID Paiement source")

    @api.depends('encaissement', 'decaissement', 'date')
    def _compute_balance(self):
        """Calcule le solde cumulé"""
        running_balance = 0
        records = self.search([], order='date asc, id asc')
        for record in records:
            running_balance += record.encaissement - record.decaissement
            for rec in self:
                if record.id == rec.id:
                    rec.balance = running_balance

    @api.model
    def refresh_flow(self):
        """Rafraîchit le flux de trésorerie à partir des paiements"""
        # Supprimer les anciennes données
        self.search([]).unlink()
        
        transactions = []
        
        # Ajouter les encaissements
        encaissements = self.env['encaissement.payment'].search([('state', '=', 'paid')])
        for enc in encaissements:
            transactions.append({
                'date': enc.date,
                'encaissement': enc.amount,
                'decaissement': 0,
                'transaction_type': 'encaissement',
                'reference': enc.reference,
                'partner_id': enc.partner_id.id,
                'payment_id': enc.id,
            })
        
        # Ajouter les décaissements
        decaissements = self.env['supplier.payment'].search([('state', '=', 'paid')])
        for dec in decaissements:
            transactions.append({
                'date': dec.date,
                'encaissement': 0,
                'decaissement': dec.amount,
                'transaction_type': 'decaissement',
                'reference': dec.reference,
                'partner_id': dec.partner_id.id,
                'payment_id': dec.id,
            })
        
        # Trier par date
        transactions.sort(key=lambda x: x['date'])
        
        # Créer les enregistrements
        for trans in transactions:
            self.create(trans)
        
        return True
    
    def action_view_source(self):
        """Voir le paiement source"""
        if self.transaction_type == 'encaissement':
            return {
                'type': 'ir.actions.act_window',
                'name': 'Encaissement',
                'res_model': 'encaissement.payment',
                'res_id': self.payment_id,
                'view_mode': 'form',
                'target': 'current',
            }
        else:
            return {
                'type': 'ir.actions.act_window',
                'name': 'Décaissement',
                'res_model': 'supplier.payment',
                'res_id': self.payment_id,
                'view_mode': 'form',
                'target': 'current',
            }