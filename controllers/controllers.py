from odoo import http
from odoo.http import request
from odoo.addons.portal.controllers.portal import CustomerPortal

class CustomPortal(CustomerPortal):

    @http.route('/my/initiative_ideas_bank', type='http', auth="user", website=True)
    def initiative_ideas_bank_form(self, **kw):
        # معالجة تقديم النموذج
        if request.httprequest.method == 'POST':
            # إنشاء فكرة جديدة مع المستخدم الحالي كمالك
            idea_vals = {
                'name': kw.get('name'),
                'idea_owner': request.env.user.partner_id.id,  # استخدام المستخدم الحالي
            }

            request.env['initiative.ideas.bank'].sudo().create(idea_vals)

            # عرض صفحة الشكر
            return request.render('initiative_ideas_bank.template_thank_you')

        # عرض النموذج
        return request.render('initiative_ideas_bank.initiative_ideas_bank_form')