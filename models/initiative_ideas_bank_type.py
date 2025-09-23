from odoo import models, fields, api
from odoo.exceptions import ValidationError
import json


class InitiativeIdeasBankType(models.Model):
    _name = 'initiative.ideas.bank.type'
    _description = 'Idea Phases'
    _order = 'sequence ,id'

    name = fields.Char('Status Name', required=True)
    sequence = fields.Integer('Sequence', required=True, default=1)
    phase_permissions = fields.Many2many(
        'res.groups',
        'idea_phase_group_rel',
        'phase_id',
        'group_id',
        string='Phase Permissions',
        domain=lambda self: [
            ('category_id', '=', self.env.ref('initiative_ideas_bank.module_category_initiative_ideas_bank').id)]
    )
    mail_template_id = fields.Many2one(
        'mail.template',
        'Email Template',
        domain="[('model', '=', 'initiative.ideas.bank')]"
    )
    button_state_name = fields.Char('Status Button Name',size = 30)
    button_pre_state_name = fields.Char('Pre Status Button Name', size = 30)
    previous_status_id = fields.Many2one(
        'initiative.ideas.bank.type',
        'Previous Status'
    )

    previous_status_id_domain = fields.Char(compute='_compute_previous_status_id')
    notify_users = fields.Many2many(
        'res.users',
        'idea_phase_notify_users_rel',
        'phase_id',
        'user_id',
        string="Notification Users"
    )
    stage = fields.Selection([
        ('normal', 'Normal'),
        ('start', 'Start'),
        ('approved', 'Approved'),
    ], string="Stage", default='normal')

    show_the_edit_button = fields.Boolean(
        'Show the edit button'
    )

    show_the_refuse_button = fields.Boolean(
        'Show Refuse button'
    )

    @api.constrains('sequence', 'name')
    def _check_unique_sequence_and_name(self):
        for record in self:
            duplicate_sequence = self.search([
                ('sequence', '=', record.sequence),
                ('id', '!=', record.id)
            ])
            if duplicate_sequence:
                raise ValidationError(
                    f"Sequence {record.sequence} is already used by another phase: {duplicate_sequence.name}. "
                    "Please choose a unique sequence."
                )

            duplicate_name = self.search([
                ('name', '=ilike', record.name),
                ('id', '!=', record.id)
            ])
            if duplicate_name:
                raise ValidationError(
                    f"The name '{record.name}' is already used by another phase. "
                    "Please choose a unique name."
                )

    # solve issue when select stage without save@api.depends('sequence')
    # def _compute_previous_status_id(self):
    #     for rec in self:
    #         domain = [('id', 'in', [])]
    #
    #         if rec.sequence:
    #             search_domain = [('sequence', '<', rec.sequence)]
    #             if rec.id and isinstance(rec.id, int):
    #                 search_domain.append(('id', '!=', rec.id))
    #
    #             previous_status = self.search(search_domain)
    #             domain = [('id', 'in', previous_status.ids)] if previous_status else [('id', 'in', [])]
    #
    #         rec.previous_status_id_domain = str(domain)


    def _compute_previous_status_id(self):
        for rec in self:
            previous_status = self.search([
                ('id', '!=', rec.id),
                ('sequence', '<', rec.sequence)
            ])
            if previous_status:
                rec.previous_status_id_domain = json.dumps([('id', 'in', previous_status.ids)])
            else:
                rec.previous_status_id_domain = json.dumps([('id', 'in', [-1])])


