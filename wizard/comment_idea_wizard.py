from odoo import models, fields, api, _
from odoo.exceptions import AccessError


class CommentIdeaWizard(models.TransientModel):
    _name = 'comment.idea.wizard'
    _description = 'Comment Idea Wizard'

    idea_id = fields.Many2one('initiative.ideas.bank', 'Idea')
    reason = fields.Text('Comment', required=True)

    @api.model
    def default_get(self, fields):
        res = super(CommentIdeaWizard, self).default_get(fields)
        if self._context.get('active_model') == 'initiative.ideas.bank' and self._context.get('active_id'):
            res['idea_id'] = self._context['active_id']
        return res

    def action_confirm_comment(self):
        self.ensure_one()
        if not self.idea_id:
            active_id = self._context.get('active_id')
            if active_id:
                self.idea_id = active_id

        if not self.idea_id:
            raise AccessError(_("No idea selected in context"))

        idea = self.env['initiative.ideas.bank'].browse(self.idea_id.id)
        if not idea.exists():
            raise AccessError(_("Selected idea doesn't exist"))

        current_stage = idea.stage_id
        if not current_stage:
            raise AccessError(_("Current stage not found"))

        previous_stage = current_stage.previous_status_id

        self.env['idea.comment.history'].create({
            'idea_id': idea.id,
            'comment': self.reason,
            'previous_stage': current_stage.name,
            'new_stage': previous_stage.name if previous_stage else 'Unknown'
        })

        # Post message
        idea.message_post(
            body=f"Stage Change Comment: {self.reason}",
            message_type="comment"
        )

        if previous_stage:
            idea.stage_id = previous_stage.id

        return {'type': 'ir.actions.act_window_close'}