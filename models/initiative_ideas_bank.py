from odoo import models, fields, api, _
from odoo.exceptions import AccessError, ValidationError


class InitiativeIdeasBank(models.Model):
    _name = 'initiative.ideas.bank'
    _inherit = ['mail.thread']
    _description = 'Idea Bank'

    def _default_stage_id(self):
        return self.env['initiative.ideas.bank.type'].search([], limit=1)

    name = fields.Char(
        'Idea Title',
        required=True
    )

    stage_id = fields.Many2one(
        'initiative.ideas.bank.type',
        'Current Status',
        default=_default_stage_id,
        tracking=1
    )

    _track_template = {
        'stage_id': {
            'initiative_ideas_bank.email_template_idea_stage_change': lambda self, record, old_stage, new_stage: bool(
                new_stage),
        },
    }

    idea_owner = fields.Many2one(
        'res.partner',
        'Idea Owner',
        required=True
    )

    action_taken = fields.Selection(
        string="",
        selection=[('create', 'Created'),
                   ('approved', 'Approved'),
                   ('refuse', 'Refuse'),
                   ('modify', 'Modify')],
        default='create'
    )

    button_label = fields.Char(
        compute="get_button_label"
    )

    button_previous_label = fields.Char(
        compute="get_button_label",
        help="Move to Previous stage"
    )

    previous_status = fields.Char(
        help="Previous stage"
    )

    comment_ids = fields.One2many(
        'idea.comment.history',
        'idea_id',
        string='Comments History'
    )
    observation_ids = fields.One2many(
        'idea.observation.history',
        'idea_id',
        string='Observations History'
    )

    has_previous_stage = fields.Boolean(
        string="Has Previous Stage",
        compute="_compute_has_previous_stage",
        store=False
    )

    check_group = fields.Boolean(
        compute="_compute_check_group",
        string="Can See Buttons"
    )
    is_last_stage = fields.Boolean(
        string="Is Last Stage",
        compute="_compute_is_last_stage",
        store=False
    )

    show_the_edit_button = fields.Boolean(
        'Show the edit button',
        compute='_compute_show_the_edit_button'
    )

    show_the_refuse_button = fields.Boolean(
        'Is  Refuse button',
        compute='_compute_show_the_refuse_button'
    )

    approved_stage = fields.Selection(related='stage_id.stage')

    @api.depends("stage_id", "stage_id.show_the_refuse_button")
    def _compute_show_the_refuse_button(self):
        for rec in self:
            rec.show_the_refuse_button = bool(rec.stage_id and rec.stage_id.show_the_refuse_button)

    @api.depends("stage_id", "stage_id.show_the_edit_button")
    def _compute_show_the_edit_button(self):
        for rec in self:
            rec.show_the_edit_button = bool(rec.stage_id and rec.stage_id.show_the_edit_button)

    @api.depends("stage_id")
    def _compute_is_last_stage(self):
        for rec in self:
            if rec.stage_id:
                max_sequence = self.env['initiative.ideas.bank.type'].search([], order='sequence desc',
                                                                             limit=1).sequence
                rec.is_last_stage = rec.stage_id.sequence == max_sequence
            else:
                rec.is_last_stage = False

    @api.depends('stage_id')
    def _compute_check_group(self):
        general_groups = self.env['res.groups'].browse([
            self.env.ref('initiative_ideas_bank.group_idea_manager').id,
            self.env.ref('initiative_ideas_bank.group_bank_idea_user').id,
            self.env.ref('initiative_ideas_bank.group_bank_idea_bank_manager').id,
            self.env.ref('initiative_ideas_bank.group_bank_idea_team_member').id,
        ])

        for rec in self:
            rec.check_group = False
            if rec.stage_id and rec.stage_id.phase_permissions:
                phase_groups = rec.stage_id.phase_permissions
                user_groups = rec.env.user.groups_id
                if (user_groups & phase_groups) and (user_groups & general_groups):
                    rec.check_group = True

    @api.depends("stage_id")
    def _compute_has_previous_stage(self):
        for rec in self:
            rec.has_previous_stage = bool(rec.stage_id and rec.stage_id.previous_status_id)

    def _track_template(self, changes):
        res = super()._track_template(changes)

        # لو الـ stage_id اتغير
        if 'stage_id' in changes:
            for idea in self:
                old_stage = idea._origin.stage_id
                new_stage = idea.stage_id

                # Debug
                print("=== STAGE CHANGED ===")
                print("OLD:", old_stage.name if old_stage else False)
                print("NEW:", new_stage.name if new_stage else False)

                # لو في تغيير فعلاً
                if old_stage == new_stage:
                # if old_stage != new_stage:
                    template = new_stage.mail_template_id
                    print("template==================", template)
                    if template:
                        emails = [email for email in new_stage.notify_users.mapped('email') if email]
                        if not emails and idea.idea_owner and idea.idea_owner.email:
                            emails = [idea.idea_owner.email]

                        if emails:
                            email_to = ",".join(emails)
                            template.with_context(
                                old_stage_name=old_stage.name if old_stage else 'No previous stage',
                                new_stage_name=new_stage.name if new_stage else 'No stage',
                                user=self.env.user.name,
                                action_taken=idea.action_taken or 'No action specified'
                            ).send_mail(
                                idea.id,
                                force_send=True,
                                email_values={
                                    'email_to': email_to
                                }
                            )
        return res

    # def write(self, vals):
    #     old_stage_ids = {idea.id: idea.stage_id for idea in self}
    #     res = super(InitiativeIdeasBank, self).write(vals)
    #     if 'stage_id' in vals:
    #         for idea in self:
    #             old_stage = old_stage_ids.get(idea.id)
    #             new_stage = idea.stage_id
    #
    #             if new_stage != old_stage:
    #                 template = new_stage.mail_template_id
    #                 if template:
    #                     emails = [email for email in new_stage.notify_users.mapped('email') if email]
    #
    #                     if not emails and idea.idea_owner and idea.idea_owner.email:
    #                         emails = [idea.idea_owner.email]
    #
    #                     if not emails:
    #                         raise ValidationError(
    #                             _("Cannot send email: No valid email found for notify_users or idea owner.")
    #                         )
    #
    #                     email_to = ','.join(emails)
    #
    #                     template.with_context(
    #                         old_stage_name=old_stage.name if old_stage else 'No previous stage',
    #                         new_stage_name=new_stage.name if new_stage else 'No stage',
    #                         user=self.env.user.name,
    #                         action_taken=idea.action_taken or 'No action specified'
    #                     ).send_mail(
    #                         idea.id,
    #                         force_send=True,
    #                         email_values={
    #                             'subject': f'Idea Stage Changed: {idea.name}',
    #                             'email_to': email_to
    #                         }
    #                     )
    #     return res

    def notify_owner_stage_change(self, old_stage=None, new_stage=None, action_taken=None, reason=None):
        """Send notification to idea owner using the standard 'Stage Change' template."""
        self.ensure_one()
        template = self.env.ref(
            'initiative_ideas_bank.email_template_idea_owner_stage_change',
            raise_if_not_found=False
        )
        if not template or not self.idea_owner or not self.idea_owner.email:
            return

        template.with_context(
            old_stage_name=old_stage or (self.stage_id.name if self.stage_id else 'None'),
            new_stage_name=new_stage or (self.stage_id.name if self.stage_id else 'None'),
            user=self.env.user.name,
            action_taken=action_taken or 'No action specified',
            reason=reason or ''
        ).send_mail(self.id, force_send=True)

    # def _notify_stage_users(self, idea, old_stage, new_stage):
    #     if not new_stage.notify_users:
    #         return
    #
    #     MailTemplate = self.env['mail.template']
    #     template = self.env.ref('initiative_ideas_bank.email_template_idea_stage_change')
    #
    #     # Debug: Verify template and context
    #     print("Template check:", bool(template))
    #     print("Context check:", {
    #         'old_stage': old_stage.name if old_stage else None,
    #         'user': self.env.user.name,
    #         'idea': idea.name
    #     })
    #
    #     # Send with proper QWeb rendering
    #     template.with_context(
    #         old_stage=old_stage,
    #         user=self.env.user
    #     ).send_mail(
    #         idea.id,
    #         force_send=True,
    #         email_values={
    #             'email_to': new_stage.notify_users.mapped('email'),
    #             'email_cc': False,
    #             'auto_delete': True
    #         }
    #     )

    def action_previous_state(self):
        self.ensure_one()
        if not self.stage_id or not self.stage_id.previous_status_id:
            raise AccessError(_("No previous stage available"))
        return {
            'type': 'ir.actions.act_window',
            'name': 'Add Comment ',
            'res_model': 'comment.idea.wizard',
            'view_mode': 'form',
            'target': 'new',
            'active_id': self.id,
            'active_model': 'initiative.ideas.bank',
        }

    @api.depends("stage_id")
    def get_button_label(self):
        for rec in self:
            # Reset default values
            rec.button_label = "Next"
            rec.button_previous_label = "Previous"

            if rec.stage_id:
                rec.button_label = rec.stage_id.button_state_name or "Next"
                rec.button_previous_label = rec.stage_id.button_pre_state_name or "Previous"

    def action_approve(self):
        for rec in self:
            current_stage = rec.stage_id

            if not current_stage:
                first_stage = self.env['initiative.ideas.bank.type'].search(
                    [], order='sequence ASC, id ASC', limit=1)
                if first_stage:
                    rec.stage_id = first_stage.id
                    print(f"{rec.id} first stage: {first_stage.name}")
                continue

            # Find next stage in sequence
            next_stage = self.env['initiative.ideas.bank.type'].search([
                '|',
                ('sequence', '>', current_stage.sequence),
                '&',
                ('sequence', '=', current_stage.sequence),
                ('id', '>', current_stage.id)
            ], order='sequence ASC, id ASC', limit=1)

            if next_stage:
                rec.stage_id = next_stage.id
            else:
                pass

            rec.action_taken = "approved"

        return True

    # ========================================= return to first stage_id =========================================
    # def modify_idea(self):
    #     self.ensure_one()
    #     first_status = self.env['initiative.ideas.bank.type'].search([], order='sequence asc', limit=1)
    #
    #     if first_status:
    #         self.stage_id = first_status.id
    #         self.action_taken = 'modify'
    #     return {
    #         'type': 'ir.actions.act_window',
    #         'name': 'Modify Idea',
    #         'res_model': 'modify.idea.wizard',
    #         'view_mode': 'form',
    #         'target': 'new',
    #         'active_id': self.id,
    #     }

    def modify_idea(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Modify Idea',
            'res_model': 'modify.idea.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {'default_idea_id': self.id},
        }

    def action_refuse(self):
        return {
            'type': 'ir.actions.act_window',
            'name': 'Refuse Reason',
            'res_model': 'refuse.reason.wizard',
            'view_mode': 'form',
            'target': 'new',
        }


class IdeaCommentHistory(models.Model):
    _name = 'idea.comment.history'
    _description = 'Idea Comment History'
    _order = 'create_date desc'

    idea_id = fields.Many2one('initiative.ideas.bank', string='Idea')
    comment = fields.Text('Comment', required=True)
    user_id = fields.Many2one('res.users', string='Added By', default=lambda self: self.env.user)
    date = fields.Datetime('Date', default=fields.Datetime.now)
    previous_stage = fields.Char('Previous Stage')
    new_stage = fields.Char('New Stage')


class IdeaObservationHistory(models.Model):
    _name = 'idea.observation.history'
    _description = 'Idea Observation History'
    _order = 'create_date desc'

    idea_id = fields.Many2one('initiative.ideas.bank', string='Idea')
    observations = fields.Text('Observations', required=True)
    user_id = fields.Many2one('res.users', string='Added By', default=lambda self: self.env.user)
    date = fields.Datetime('Date', default=fields.Datetime.now)
    previous_stage = fields.Char('Previous Stage')
    new_stage = fields.Char('New Stage')
