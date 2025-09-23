from odoo import models, fields, api, _
from odoo.exceptions import UserError


class RefuseReasonWizard(models.TransientModel):
    _name = 'refuse.reason.wizard'
    _description = 'Refuse Reason Wizard'

    idea_id = fields.Many2one('initiative.ideas.bank', 'Idea', required=True)
    reason = fields.Text('Refusal Reason', required=True)

    def action_confirm_refusal(self):
        self.ensure_one()
        if not self.reason:
            raise UserError(_("Please provide a refusal reason."))

        # Post message to chatter
        self.idea_id.message_post(
            body=_("Idea refused. Reason: %s") % self.reason,
            subtype_xmlid="mail.mt_note"
        )

        # Optionally: Set idea to a refused state if you have one
        # refused_stage = self.env['initiative.ideas.bank.type'].search([('name','=','Refused')], limit=1)
        # if refused_stage:
        #     self.idea_id.stage_id = refused_stage.id

        return {'type': 'ir.actions.act_window_close'}
