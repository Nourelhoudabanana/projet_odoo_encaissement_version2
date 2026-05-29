from odoo import models, fields, api, _
from odoo.exceptions import UserError

class PaymentTraceabilityLog(models.Model):
    _name = 'payment.traceability.log'
    _description = 'Traçabilité des actions sur les paiements'
    _order = 'create_date desc'
    _rec_name = 'action'

    action = fields.Char(string="Action", required=True)
    model_name = fields.Char(string="Modèle", required=True)
    record_id = fields.Integer(string="ID Enregistrement")
    record_name = fields.Char(string="Nom Enregistrement")
    user_id = fields.Many2one('res.users', string="Utilisateur", default=lambda self: self.env.user)
    create_date = fields.Datetime(string="Date", default=fields.Datetime.now)
    old_values = fields.Text(string="Anciennes valeurs")
    new_values = fields.Text(string="Nouvelles valeurs")
    ip_address = fields.Char(string="Adresse IP")
    
    @api.model
    def log_action(self, model_name, record_id, record_name, action, old_values=None, new_values=None):
        """Enregistre une action dans les logs de traçabilité"""
        self.create({
            'action': action,
            'model_name': model_name,
            'record_id': record_id,
            'record_name': record_name,
            'old_values': old_values,
            'new_values': new_values,
            'ip_address': self.env.context.get('ip_address', ''),
        })
    
    def action_view_record(self):
        """Voir l'enregistrement source"""
        if self.model_name and self.record_id:
            model = self.env[self.model_name]
            record = model.browse(self.record_id)
            if record.exists():
                return {
                    'type': 'ir.actions.act_window',
                    'name': f'Voir: {self.record_name}',
                    'res_model': self.model_name,
                    'res_id': self.record_id,
                    'view_mode': 'form',
                    'target': 'current',
                }
        return True