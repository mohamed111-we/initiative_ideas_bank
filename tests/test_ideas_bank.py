
from odoo.tests.common import TransactionCase, tagged
from odoo.exceptions import AccessError

@tagged('ideas_bank')
class TestInitiativeIdeasBank(TransactionCase):
    def setUp(self):
        super(TestInitiativeIdeasBank, self).setUp()
        self.user_admin = self.env.ref('base.user_admin')
        self.user_demo = self.env.ref('base.user_demo')
        self.group_idea_user = self.env.ref('initiative_ideas_bank.group_bank_idea_user')
        self.group_idea_bank_manager = self.env.ref('initiative_ideas_bank.group_bank_idea_bank_manager')
        self.group_idea_team_member = self.env.ref('initiative_ideas_bank.group_bank_idea_team_member')

        # Set up a user with the correct group for modify permission
        self.user_demo.write({'groups_id': [(4, self.group_idea_user.id)]})

        # Create test idea phases
        self.phase_1 = self.env['initiative.ideas.bank.type'].create({
            'name': 'Phase 1 - Proposed',
            'sequence': 10,
            'phase_permissions': [(4, self.group_idea_user.id)],
            'notify_users': self.user_admin.id,
        })
        self.phase_2 = self.env['initiative.ideas.bank.type'].create({
            'name': 'Phase 2 - Approved',
            'sequence': 20,
            'previous_status_id': self.phase_1.id,
            'notify_users': self.user_admin.id,
        })
        self.phase_3 = self.env['initiative.ideas.bank.type'].create({
            'name': 'Phase 3 - In Progress',
            'sequence': 30,
            'previous_status_id': self.phase_2.id,
        })

        # Create test idea
        self.idea = self.env['initiative.ideas.bank'].create({
            'name': 'Test Idea',
            'stage_id': self.phase_1.id,
            'idea_owner': self.user_demo.partner_id.id,
        })
        # Reset mail.template to avoid interference with other tests
        self.env.ref('initiative_ideas_bank.email_template_idea_stage_change').write({
            'email_to': '${object.stage_id.notify_users.email or ""}'
        })


    def test_01_action_approve_stage_progression(self):
        """Test action_approve moves to the next sequential stage."""
        self.env.user = self.user_demo
        self.idea.write({'stage_id': self.phase_1.id})
        self.idea.action_approve()
        self.assertEqual(self.idea.stage_id, self.phase_2)

    def test_02_action_previous_state_wizard_launch(self):
        """Test if action_previous_state correctly opens the wizard and sets the stage back."""
        self.env.user = self.user_admin
        self.idea.write({'stage_id': self.phase_2.id})

        action = self.idea.action_previous_state()
        self.assertEqual(action['res_model'], 'comment.idea.wizard')
        self.assertEqual(action['target'], 'new')
        self.assertEqual(action['view_mode'], 'form')

    def test_03_comment_idea_wizard_action(self):
        """Test the full functionality of the Comment Idea Wizard."""
        self.env.user = self.user_admin
        self.idea.write({'stage_id': self.phase_2.id})

        wizard = self.env['comment.idea.wizard'].with_context(active_id=self.idea.id).create({
            'reason': "Moving back to review."
        })
        wizard.action_confirm_comment()

        self.assertEqual(self.idea.stage_id.id, self.phase_1.id)

        # Check if comment history was created
        comment_history = self.env['idea.comment.history'].search([('idea_id', '=', self.idea.id)])
        self.assertTrue(comment_history)
        self.assertEqual(comment_history[0].comment, "Moving back to review.")
        self.assertEqual(comment_history[0].previous_stage, self.phase_2.name)
        self.assertEqual(comment_history[0].new_stage, self.phase_1.name)

        messages = self.idea.message_ids
        self.assertTrue(any("Stage Change Comment: Moving back to review." in message.body for message in messages))

    def test_04_check_modify_permission_success(self):
        """Test modify permission for a user with the correct group."""
        self.env.user = self.user_demo
        self.assertTrue(self.idea._check_modify_permission())



    def test_05_modify_idea_wizard_action(self):
        """Test the full functionality of the Modify Idea Wizard."""
        self.env.user = self.user_demo
        self.idea.write({'stage_id': self.phase_2.id})

        first_stage = self.env['initiative.ideas.bank.type'].search([], order='sequence asc', limit=1)

        wizard = self.env['modify.idea.wizard'].with_context(active_id=self.idea.id).create({
            'observations': "Revisiting the idea based on feedback."
        })
        wizard.action_confirm_modifications()

        self.assertEqual(self.idea.stage_id, first_stage)

        observation_history = self.env['idea.observation.history'].search([('idea_id', '=', self.idea.id)])
        self.assertTrue(observation_history)
        self.assertEqual(observation_history[0].observations, "Revisiting the idea based on feedback.")
        self.assertEqual(observation_history[0].previous_stage, self.phase_2.name)
        self.assertEqual(observation_history[0].new_stage, first_stage.name)

        messages = self.idea.message_ids
        self.assertTrue(any(
            "Modification Observations: Revisiting the idea based on feedback." in message.body for message in
            messages))