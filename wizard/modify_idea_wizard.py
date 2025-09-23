from odoo import models, fields, api, _


class ModifyIdeaWizard(models.TransientModel):
    _name = 'modify.idea.wizard'
    _description = 'Modify Idea Wizard'

    idea_id = fields.Many2one('initiative.ideas.bank', 'Idea')
    observations = fields.Text('Observations', required=True)

    @api.model
    def default_get(self, fields):
        res = super(ModifyIdeaWizard, self).default_get(fields)
        if self._context.get('active_model') == 'initiative.ideas.bank' and self._context.get('active_id'):
            res['idea_id'] = self._context['active_id']
        return res

    def action_confirm_modifications(self):
        self.ensure_one()
        idea = self.env['initiative.ideas.bank'].browse(self._context.get('active_id'))

        previous_stage = idea.stage_id.previous_status_id
        print('previous_stage=========',previous_stage)

        if not previous_stage:
            previous_stage = self.env['initiative.ideas.bank.type'].search(
                [], order='sequence asc', limit=1
            )

        current_stage = idea.stage_id

        self.env['idea.observation.history'].create({
            'idea_id': idea.id,
            'observations': self.observations,
            'previous_stage': current_stage.name if current_stage else 'None',
            'new_stage': previous_stage.name if previous_stage else 'None'
        })

        idea.message_post(
            body=f"Modification Observations: {self.observations}",
            message_type="comment"
        )

        idea.write({
            'stage_id': previous_stage.id,
            'action_taken': 'modify'
        })

        return {'type': 'ir.actions.act_window_close'}