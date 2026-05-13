from odoo import models, fields, api, _
import io
import base64
from openpyxl import Workbook

class ExportXLSXWizard(models.TransientModel):
    _name = 'export.xlsx.wizard'
    _description = 'Export Excel'

    model_name = fields.Selection([
        ('encaissement.payment', 'Encaissements'),
        ('supplier.payment', 'Décaissements'),
        ('transaction.history', 'Historique transactions'),
        ('client.balance', 'Soldes Clients'),
    ], string="Type de rapport", required=True)
    file_data = fields.Binary(string="Fichier", readonly=True)
    file_name = fields.Char(string="Nom du fichier")
    date_from = fields.Date(string="Date début")
    date_to = fields.Date(string="Date fin")

    def action_export(self):
        data = self._get_data()
        wb = Workbook()
        ws = wb.active
        ws.title = self.model_name
        
        # En-têtes
        headers = self._get_headers()
        for col, header in enumerate(headers, 1):
            ws.cell(row=1, column=col, value=header)
        
        # Données
        for row, record in enumerate(data, 2):
            for col, value in enumerate(self._get_row_values(record), 1):
                ws.cell(row=row, column=col, value=value)
        
        # Sauvegarde
        fp = io.BytesIO()
        wb.save(fp)
        fp.seek(0)
        
        self.write({
            'file_data': base64.b64encode(fp.read()),
            'file_name': f'{self.model_name}_{fields.Date.today()}.xlsx'
        })
        
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'export.xlsx.wizard',
            'res_id': self.id,
            'view_mode': 'form',
            'target': 'new',
        }
    
    def _get_headers(self):
        return {
            'encaissement.payment': ['Référence', 'Client', 'Montant', 'Mode', 'Date', 'État'],
            'supplier.payment': ['Référence', 'Fournisseur', 'Montant', 'Mode', 'Date', 'État'],
            'transaction.history': ['Date', 'Type', 'Référence', 'Client', 'Montant', 'Mode', 'Facture'],
            'client.balance': ['Client', 'Solde dû', 'Montant retard', 'Dernier paiement', 'Nb factures'],
        }.get(self.model_name, [])