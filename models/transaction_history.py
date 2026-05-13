from odoo import models, fields, api, _

class TransactionHistory(models.Model):
    _name = 'transaction.history'
    _description = 'Historique des transactions'
    _order = 'date desc'
    _rec_name = 'reference'

    date = fields.Date(string="Date", required=True)
    type = fields.Selection([
        ('encaissement', 'Encaissement'),
        ('decaissement', 'Décaissement'),
    ], string="Type", required=True)
    reference = fields.Char(string="Référence", required=True)
    partner_id = fields.Many2one('res.partner', string="Client/Fournisseur")
    amount = fields.Float(string="Montant", required=True)
    payment_method = fields.Selection([
        ('cash', 'Espèces'),
        ('check', 'Chèque'),
        ('bank', 'Virement'),
    ], string="Mode de paiement")
    invoice_ref = fields.Char(string="Facture")
    user_id = fields.Many2one('res.users', string="Créé par")
    state = fields.Char(string="État")
    payment_id = fields.Integer(string="ID Paiement source")

    @api.model
    def refresh_history(self):
        """Rafraîchit l'historique depuis les paiements existants"""
        # Supprimer l'ancien historique
        self.search([]).unlink()
        
        # Ajouter les encaissements
        encaissements = self.env['encaissement.payment'].search([('state', 'in', ['confirmed', 'paid'])])
        for enc in encaissements:
            # Récupérer les noms des factures
            invoice_names = enc.invoice_ids.mapped('name')
            invoice_ref = ', '.join(invoice_names) if invoice_names else ''
            
            self.create({
                'date': enc.date,
                'type': 'encaissement',
                'reference': enc.reference,
                'partner_id': enc.partner_id.id,
                'amount': enc.amount,
                'payment_method': enc.payment_method,
                'invoice_ref': invoice_ref,
                'user_id': enc.create_uid.id,
                'state': enc.state,
                'payment_id': enc.id,
            })
        
        # Ajouter les décaissements
        decaissements = self.env['supplier.payment'].search([('state', 'in', ['confirmed', 'paid'])])
        for dec in decaissements:
            invoice_ref = dec.invoice_id.name if dec.invoice_id else ''
            
            self.create({
                'date': dec.date,
                'type': 'decaissement',
                'reference': dec.reference,
                'partner_id': dec.partner_id.id,
                'amount': dec.amount,
                'payment_method': dec.payment_method,
                'invoice_ref': invoice_ref,
                'user_id': dec.create_uid.id,
                'state': dec.state,
                'payment_id': dec.id,
            })
        
        return True
    
    def action_view_source(self):
        """Voir le paiement source"""
        if self.type == 'encaissement':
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