"""
دستور Seed داده اولیه — محتوای دقیق فرانت‌اند فعلی:
python manage.py seed_initial_data [--force] [--demo-users]

- گروه‌های نقش با ماتریس دسترسی
- ادمین ارشد (از .env: ADMIN_USERNAME/ADMIN_PASSWORD)
- تنظیمات سایت، اسلایدها، صفحه اصلی + سکشن‌ها، جوایز، داوران، FAQ، آمار، منو، فرم‌ها
"""
import os

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.contrib.contenttypes.models import ContentType
from django.core.management.base import BaseCommand
from django.db import transaction

from core import roles

User = get_user_model()


def _grant_levels(group, app_label, levels):
    """اعطای سطوح دسترسی (view/add/change/delete) همه مدل‌های یک اپ به گروه"""
    from django.apps import apps
    for model in apps.get_app_config(app_label).get_models():
        if model._meta.app_label != app_label:
            continue
        ct = ContentType.objects.get_for_model(model)
        for level in levels:
            codename = f'{level}_{model._meta.model_name}'
            perm = Permission.objects.filter(content_type=ct, codename=codename).first()
            if perm:
                group.permissions.add(perm)


class Command(BaseCommand):
    help = 'Seed داده اولیه CMS — دقیقاً مطابق محتوای فرانت‌اند فعلی'

    def add_arguments(self, parser):
        parser.add_argument('--demo-users', action='store_true',
                            help='ساخت کاربران نمونه برای هر نقش (رمز: Demo1234!)')

    @transaction.atomic
    def handle(self, *args, **options):
        self.stdout.write('⏳ در حال Seed کردن داده اولیه...')

        self._seed_role_groups()
        admin = self._seed_admin_user(options)
        if options.get('demo_users'):
            self._seed_demo_users()
        self._seed_site_settings()
        self._seed_slider()
        page = self._seed_home_page()
        self._seed_content_modules()
        self._seed_menu()
        self._seed_forms()
        self._seed_contact_info()

        self.stdout.write(self.style.SUCCESS('✅ Seed کامل شد.'))
        self.stdout.write(f'   ادمین: {admin.username} — رمز از متغیر ADMIN_PASSWORD (پیش‌فرض: admin123)')
        self.stdout.write('   ورود API: POST /api/v1/auth/login/ {"username": "...", "password": "..."}')

    # ------------------------------------------------------------
    def _seed_role_groups(self):
        for role_code, level_map in roles.ROLE_PERMISSION_LEVELS.items():
            group, created = Group.objects.get_or_create(name=f'role:{role_code}')
            group.permissions.clear()
            for app_label, levels in level_map.items():
                _grant_levels(group, app_label, levels)
            if created:
                self.stdout.write(f'  + گروه نقش ساخته شد: {role_code}')

    def _seed_admin_user(self, options):
        username = os.environ.get('ADMIN_USERNAME', 'admin')
        email = os.environ.get('ADMIN_EMAIL', 'admin@minabmemorial.ir')
        password = os.environ.get('ADMIN_PASSWORD', 'admin123')
        admin = User.objects.filter(username=username).first()
        if not admin:
            admin = User.objects.create_superuser(
                username=username, email=email, password=password,
                first_name='مدیر', last_name='کل')
            self.stdout.write(f'  + مدیر ارشد ساخته شد: {username}')
        else:
            admin.role = roles.SUPER_ADMIN
            admin.save()
        return admin

    def _seed_demo_users(self):
        demo = [
            (roles.CONTENT_MANAGER, 'content_manager', 'مدیر محتوا'),
            (roles.MEDIA_MANAGER, 'media_manager', 'مدیر رسانه'),
            (roles.EDITOR, 'editor', 'ویراستار نمونه'),
        ]
        for role, username, name in demo:
            user, created = User.objects.get_or_create(
                username=username,
                defaults={'email': f'{username}@minabmemorial.ir', 'first_name': name,
                          'role': role, 'is_staff': True})
            if created:
                user.set_password('Demo1234!')
                user.save()
                self.stdout.write(f'  + کاربر نمونه: {username} / Demo1234!')

    def _seed_site_settings(self):
        from settings_app.models import SiteSetting
        SiteSetting.get_solo()
        self.stdout.write('  + تنظیمات سایت')

    def _seed_slider(self):
        from sliders.models import SliderGroup, Slide
        group, _ = SliderGroup.objects.get_or_create(
            code='hero', defaults={'name': 'اسلایدر اصلی (هیرو)', 'sort_order': 1})
        slides = [
            dict(badge='آزاد برای طراحان، معماران و شهرسازان',
                 title='مسابقه بین‌المللی طراحی منظر<br>و فضای یادمانی گلزار شهدای میناب',
                 subtitle='میناب؛ علیه فراموشی. پاسداشت یاد شهدای بی‌گناه و تبدیل سوگ به ایستادگی در برابر خشونت.',
                 image='https://images.unsplash.com/photo-1518005020951-eccb494ad742?auto=format&fit=crop&q=80&w=1920',
                 buttons=[('📄 دریافت راهنما', '#documents', 'outline'),
                          ('✍️ ثبت‌نام در مسابقه', '#register', 'primary')]),
            dict(badge='معماری؛ فراتر از تسلی',
                 title='برای صلح، زندگی و یادبود',
                 subtitle='طراحی منظری یادمانی در ۸۰۰۰ مترمربع از آرامستان اصلی میناب.',
                 image='https://images.unsplash.com/photo-1600585154340-be6161a56a0c?auto=format&fit=crop&q=80&w=1920',
                 buttons=[('🎯 مضمون مسابقه', '#theme', 'outline'),
                          ('✍️ ثبت‌نام کنید', '#register', 'primary')]),
            dict(badge='۲۴.۵ میلیارد ریال مجموع جوایز',
                 title='فرصتی برای خلق اثری ماندگار',
                 subtitle='از معماران و طراحان سراسر جهان دعوت می‌شود در این رویداد بین‌المللی مشارکت کنند.',
                 image='https://images.unsplash.com/photo-1506905925346-21bda4d32df4?auto=format&fit=crop&q=80&w=1920',
                 buttons=[('🏆 مشاهده جوایز', '#prizes', 'outline'),
                          ('✍️ شروع کنید', '#register', 'primary')]),
        ]
        for idx, s in enumerate(slides, start=1):
            if not Slide.objects.filter(group=group, sort_order=idx).exists():
                b1, b2 = s['buttons']
                Slide.objects.create(
                    group=group, badge=s['badge'], title=s['title'], subtitle=s['subtitle'],
                    external_image_url=s['image'],
                    button1_text=b1[0], button1_link=b1[1], button1_style=b1[2],
                    button2_text=b2[0], button2_link=b2[1], button2_style=b2[2],
                    sort_order=idx, is_active=True)
        self.stdout.write('  + اسلایدشو (۳ اسلاید)')

    def _seed_home_page(self):
        from cms.models import Page, Section, SectionItem
        page, created = Page.objects.get_or_create(
            slug='home',
            defaults=dict(
                title='مسابقه بین‌المللی طراحی منظر گلزار شهدای میناب',
                description='میناب؛ علیه فراموشی — صفحه اصلی سایت مسابقه',
                status=Page.Status.PUBLISHED, is_home=True, sort_order=1,
                seo_title='مسابقه بین‌المللی طراحی منظر و فضای یادمانی گلزار شهدای میناب',
                seo_description='میناب؛ علیه فراموشی. پاسداشت یاد شهدای بی‌گناه و تبدیل سوگ به ایستادگی در برابر خشونت.',
            ))
        if created:
            page.publish()

        sections_data = [
            dict(slug='why-minab', title='میناب؛ چرا؟', section_type='text-blocks',
                 blocks=[
                     ('میناب؛ علیه فراموشی',
                      'فاجعه در لحظه‌ای رخ می‌دهد؛ اما در همان لحظه تمام نمی‌شود. فاجعه در زندگی کسانی که با پیامدهای آن درگیر می‌شوند، ادامه می‌یابد.'),
                     ('نهم اسفند؛ فاجعه',
                      'میناب، شهری در جنوب ایران، صبح روز نهم اسفندماه ۱۴۰۴ مثل هر روز دیگر، فرزندانش را به مدرسه فرستاد.'),
                     ('میناب؛ روایتِ دگرگونی مکان',
                      'برخی مکان‌ها با آنچه در آنها ساخته شده است، تعریف می‌شوند؛ برخی دیگر با آنچه بر سر آنها گذشته است.'),
                 ]),
            dict(slug='theme', title='فصل اول: هدف و مضمون مسابقه', section_type='content-list',
                 settings={'heading': 'معماری؛ فراتر از تسلی برای صلح و زندگی'},
                 items=[
                     ('یادبود', 'پاسداشت حقیقتِ آنچه رخ داده و حفظ یاد شهدا برای نسل‌های آینده.'),
                     ('تسلی', 'فراهم آوردن فضایی برای حضور، سوگواری، درنگ و کاستن از رنج بازماندگان.'),
                     ('همدلی', 'تقویت پیوندهای انسانی و تبدیل رنج فردی به تجربه‌ای مشترک از همدردی.'),
                     ('صلح و زندگی', 'گشودن افقی رو به آینده؛ گذار از سوگ به مسئولیت اخلاقی.'),
                 ]),
            dict(slug='program', title='برنامۀ طراحی', section_type='content-list',
                 settings={'heading': 'اجزای اصلی برنامۀ طراحی'},
                 items=[
                     ('هستۀ مرکزی منظر', 'محدودۀ خاک‌سپاری و مزار شهدا.'),
                     ('فضای باز و مشترک', 'برای برگزاری مراسم و تجمعات مردم.'),
                     ('فضای ورودی و لبه', 'پیوند با شهر و بافت مسکونی.'),
                     ('مسیرهای حرکتی', 'دسترسی پیاده مطلوب.'),
                     ('فضاهای مکث و تأمل', 'برای کاهش رنج و آرامش‌بخشی.'),
                     ('بنای فرهنگی', 'حداکثر ۲۰۰ مترمربع.'),
                     ('فضای خدمات', 'حداکثر ۱۰۰ مترمربع.'),
                     ('یادمان', 'طراحی یادمان قابل ساخت.'),
                 ]),
            dict(slug='calendar', title='تقویم مسابقه', section_type='timeline',
                 items=[
                     ('۲ شهریور ۱۴۰۵', 'انتشار فراخوان'),
                     ('۵ آبان ۱۴۰۵', 'مهلت ثبت‌نام در مسابقه'),
                     ('۷ آبان ۱۴۰۵', 'پایان مهلت طرح پرسش‌ها'),
                     ('۲۱ آبان ۱۴۰۵', 'آغاز ارسال آثار'),
                     ('۲۶ آبان ۱۴۰۵', 'پایان مهلت ارسال آثار'),
                     ('۱۴ آذر ۱۴۰۵', 'اعلام نتایج داوری'),
                 ]),
            dict(slug='documents', title='نقشه‌ها و اسناد راهنما', section_type='documents',
                 items=[
                     ('کتابچه راهنما', '#'),
                     ('نقشه‌های فنی و فرم‌ها', '#'),
                     ('نقشه‌ها و مدارک راهنما', '#'),
                     ('عکس و فیلم از سایت', '#'),
                     ('عکس و فیلم از میناب', '#'),
                     ('اسناد تکمیلی', '#'),
                 ]),
            dict(slug='eligibility', title='شرکت‌کنندگان مجاز', section_type='text-blocks',
                 blocks=[
                     ('چه کسانی می‌توانند شرکت کنند؟',
                      'دانش‌آموختگان مقطع کارشناسی و بالاتر رشته‌های معماری، شهرسازی و گرایش‌های مرتبط، '
                      'دفاتر حرفه‌ای و شرکت‌های مهندسان مشاور. شرکت به‌صورت فردی یا گروهی امکان‌پذیر است. '
                      'دانشجویان و هنرمندان سایر رشته‌ها می‌توانند در قالب گروه‌های میان‌رشته‌ای شرکت کنند.'),
                 ]),
            dict(slug='prizes', title='جوایز مسابقه', section_type='prizes'),
            dict(slug='jury', title='هیئت داوران', section_type='jury'),
            dict(slug='faq', title='پرسش‌های متداول', section_type='faq'),
        ]
        # سکشن‌های جدید در صفحات موجود به انتها اضافه می‌شوند تا ترتیب فعلی خراب نشود
        existing_max = max([s.sort_order for s in page.sections.all()] or [0])
        for idx, data in enumerate(sections_data, start=1):
            section, s_created = Section.objects.get_or_create(
                page=page, slug=data['slug'],
                defaults=dict(title=data['title'], section_type=data['section_type'],
                              settings=data.get('settings', {}),
                              content=data.get('content', {}),
                              sort_order=idx if existing_max == 0 else existing_max + idx,
                              is_active=True))
            is_documents = data['section_type'] == 'documents'
            is_timeline = data['section_type'] == 'timeline'
            raw_items = (data.get('blocks') or data.get('items') or [])
            for item_idx, (title, desc) in enumerate(raw_items, start=1):
                if not SectionItem.objects.filter(section=section, title=title).exists():
                    SectionItem.objects.create(
                        section=section,
                        title=title,
                        link_url=desc if is_documents else '',
                        body_text='' if (is_timeline or is_documents) else desc,
                        description=desc if is_timeline else '',
                        sort_order=item_idx, is_active=True)
        # اعمال ترتیب مرجع روی سکشن‌های مرجع (سکشن‌های سفارشی اضافی در انتها حفظ می‌شوند)
        reference_order = {d['slug']: i for i, d in enumerate(sections_data, start=1)}
        offset = len(sections_data)
        extras = [s for s in page.sections.all() if s.slug not in reference_order]
        for section in page.sections.all():
            new_order = reference_order.get(section.slug)
            if new_order and section.sort_order != new_order:
                section.sort_order = new_order
                section.save(update_fields=['sort_order'])
        for j, section in enumerate(extras, start=1):
            if section.sort_order <= offset:
                section.sort_order = offset + j
                section.save(update_fields=['sort_order'])
        self.stdout.write(f'  + صفحه اصلی و {len(sections_data)} سکشن')
        return page

    def _seed_content_modules(self):
        from content.models import Award, FAQItem, JuryMember, Statistic

        awards = [
            ('رتبه نخست', '۱۲ میلیارد ریال', False),
            ('رتبه دوم', '۶ میلیارد ریال', False),
            ('رتبه سوم', '۳ میلیارد ریال', False),
            ('رتبه چهارم', '۲ میلیارد ریال', False),
            ('رتبه پنجم', '۱.۵ میلیارد ریال', False),
            ('تقدیرنامه ویژه', '۸ مورد', True),
        ]
        for idx, (rank, amount, special) in enumerate(awards, start=1):
            Award.objects.get_or_create(
                rank_title=rank,
                defaults=dict(amount_text=amount, special=special, sort_order=idx,
                              status='published'))
        self.stdout.write(f'  + {len(awards)} جایزه')

        jury = [
            ('مهدی حجت', 'معمار، پژوهشگر و استاد دانشگاه، ایران',
             'حفاظت از بناهای تاریخی',
             'دارای کارشناسی ارشد معماری از دانشگاه تهران و دکترای حفاظت از بناهای تاریخی از دانشگاه یورک انگلستان. سابقه ریاست سازمان میراث فرهنگی کشور.'),
            ('نادر تهرانی', 'معمار، طراح و مدرس، ایرانی-آمریکایی',
             'طراحی و فناوری ساخت',
             'فارغ‌التحصیل Harvard Graduate School of Design و بنیان‌گذار دفتر NADAAA. سابقه ریاست گروه معماری MIT.'),
            ('سید محمد بهشتی شیرازی', 'معمار، پژوهشگر و مدیر فرهنگی، ایران',
             'میراث فرهنگی و باغ ایرانی',
             'عضو پیوسته فرهنگستان هنر و سابقه ریاست پژوهشگاه میراث فرهنگی و گردشگری.'),
            ('فرانسواز نِ تِپِه', 'معمار، فرانسه',
             'معماری زمینه‌گرا',
             'بنیان‌گذار دفتر Beckmann-N’Thépé. برنده جایزه Femme Architecte در سال ۲۰۲۳.'),
            ('احمد نادعلیان', 'هنرمند و پژوهشگر هنرهای محیطی، ایران',
             'هنر محیطی و تعاملی',
             'دارای دکترای فلسفه هنر. از چهره‌های شناخته‌شده هنر محیطی ایران در عرصه بین‌المللی.'),
            ('میشل روخکیند', 'معمار، مکزیک',
             'نوآوری در طراحی',
             'بنیان‌گذار دفتر Rojkind Arquitectos. متمرکز بر نوآوری در طراحی و فناوری ساخت.'),
            ('شیوا آراسته', 'معمار و شهرساز، ایران',
             'هویت‌بخشی به معماری مسکن',
             'بنیان‌گذار دفتر پلسار پارت. متمرکز بر زبان الگوی خانه ایرانی و حفاظت از بافت‌های تاریخی.'),
            ('علی سوداگران', 'معمار، ایران',
             'معماری تاریخی و فرهنگی',
             'بنیان‌گذار دفتر معماری استاک. متمرکز بر حفاظت و احیای بافت‌های تاریخی.'),
            ('محمدرضا نیک‌بخت', 'معمار و مرمتگر، ایران',
             'مرمت و احیای بناهای تاریخی',
             'بنیان‌گذار مهندسان مشاور زندیگان. طراح و ناظر بیش از ۲۰۰ پروژه و مرمت بناهای تاریخی متعدد.'),
        ]
        for idx, (name, role, specialty, bio) in enumerate(jury, start=1):
            member, created = JuryMember.objects.get_or_create(
                full_name=name,
                defaults=dict(role_title=role, specialty=specialty, bio=bio,
                              sort_order=idx, status='published'))
            # Top-up: اگر عضو موجود تخصص خالی دارد، از محتوای مرجع پر می‌شود
            if not created and not member.specialty:
                member.specialty = specialty
                member.save(update_fields=['specialty'])
        self.stdout.write(f'  + {len(jury)} عضو هیئت داوران')

        faqs = [
            ('هدف از برگزاری مسابقه چیست؟',
             'ارائه طرحی برای سامان‌دهی و ارتقای کیفیت فضایی و منظر قسمتی از آرامستان اصلی میناب.'),
            ('زمین مسابقه در کجا قرار دارد؟',
             'بخشی از آرامستان اصلی شهر میناب، بهشت زهرا (س).'),
            ('چه کسانی می‌توانند در مسابقه شرکت کنند؟',
             'دانش‌آموختگان کارشناسی و بالاتر رشته‌های معماری، شهرسازی و گرایش‌های مرتبط، دفاتر حرفه‌ای و شرکت‌های مهندسان مشاور.'),
            ('آیا دانشجویان رشته‌های غیرمعماری می‌توانند شرکت کنند؟',
             'بله، در قالب گروه‌های میان‌رشته‌ای به شرطی که نماینده رسمی گروه دانش‌آموخته معماری یا شهرسازی باشد.'),
            ('آیا هزینه‌ای برای ثبت‌نام دریافت می‌شود؟',
             'خیر. ثبت‌نام و شرکت در مسابقه کاملاً رایگان است.'),
            ('آیا امکان ارائه چند طرح وجود دارد؟',
             'خیر. هر شرکت‌کننده یا گروه تنها مجاز به ارائه یک طرح است.'),
            ('آیا امکان تغییر در مزارها وجود دارد؟',
             'تغییر و دخل و تصرف در موقعیت قبور مجاز نیست، اما تغییر راه‌ها و مسیرها بلامانع است.'),
            ('مدارک موردنیاز برای ارائه طرح چیست؟',
             'فهرست کامل مدارک در بند ۱۷ کتابچه راهنمای مسابقه اعلام شده است.'),
            ('زبان آثار ارسالی چگونه باید باشد؟',
             'دوزبانه فارسی/انگلیسی یا فقط به زبان انگلیسی.'),
            ('نحوه ارسال آثار چگونه است؟',
             'فقط به صورت الکترونیکی از طریق داشبورد اختصاصی در پایگاه رسمی مسابقه.'),
            ('معیارهای انتخاب طرح‌ها چیست؟',
             'معیارهای ارزیابی در بند ۱۰ کتابچه راهنمای مسابقه ذکر شده است.'),
            ('نتایج مسابقه چگونه اعلام خواهد شد؟',
             'از طریق پایگاه رسمی مسابقه و پایگاه‌های خبری مربوطه.'),
            ('چگونه می‌توان پرسش‌های خود را مطرح کرد؟',
             'از طریق پست الکترونیکی به نشانی contact@minabmemorial.ir'),
        ]
        for idx, (q, a) in enumerate(faqs, start=1):
            FAQItem.objects.get_or_create(
                question=q, defaults=dict(answer=a, sort_order=idx, status='published'))
        self.stdout.write(f'  + {len(faqs)} پرسش متداول')

        stats = [
            ('۲۴.۵', 'مجموع جوایز (میلیارد ریال)', ''),
            ('رایگان', 'هزینه ثبت‌نام', ''),
            ('۵ آبان', 'مهلت ثبت‌نام', 'به پایان رسید'),
            ('۲۶ آبان', 'مهلت ارسال آثار', 'به پایان رسید'),
        ]
        for idx, (value, label, status_text) in enumerate(stats, start=1):
            Statistic.objects.get_or_create(
                value=value, label=label,
                defaults=dict(status_text=status_text, sort_order=idx, status='published'))
        self.stdout.write(f'  + {len(stats)} مورد آمار')

    def _seed_menu(self):
        from navigation.models import Menu, MenuItem
        menu, _ = Menu.objects.get_or_create(code='main', defaults={'name': 'منوی عمودی اصلی'})
        items = [
            ('hero', 'خانه', '🏠'),
            ('why-minab', 'چرا میناب؟', '📖'),
            ('theme', 'مضمون مسابقه', '🎯'),
            ('program', 'برنامه طراحی', '📐'),
            ('calendar', 'تقویم مسابقه', '📅'),
            ('prizes', 'جوایز', '🏆'),
            ('documents', 'اسناد راهنما', '📄'),
            ('jury', 'هیئت داوران', '👥'),
            ('eligibility', 'شرکت‌کنندگان', '👤'),
            ('faq', 'پرسش‌های متداول', '❓'),
        ]
        for idx, (anchor, label, icon) in enumerate(items, start=1):
            MenuItem.objects.get_or_create(
                menu=menu, anchor=anchor,
                defaults=dict(title=label, icon=icon, sort_order=idx, is_active=True))
        # Top-up ترتیب: آیتم‌های موجود بدون حذف، مطابق ترتیب مرجع مرتب می‌شوند
        for idx, (anchor, label, icon) in enumerate(items, start=1):
            mi = MenuItem.objects.filter(menu=menu, anchor=anchor).first()
            if mi and (mi.sort_order != idx or mi.title != label or mi.icon != icon):
                mi.sort_order, mi.title, mi.icon = idx, label, icon
                mi.save(update_fields=['sort_order', 'title', 'icon'])
        self.stdout.write(f'  + منوی اصلی ({len(items)} آیتم)')

    def _seed_forms(self):
        from forms.models import FormDefinition
        forms = [
            ('individual', 'ثبت‌نام فردی مسابقه', FormDefinition.FormType.INDIVIDUAL),
            ('group', 'ثبت‌نام گروهی (تیمی) مسابقه', FormDefinition.FormType.GROUP),
            ('legal', 'ثبت‌نام حقوقی (شرکت/دفتر معماری)', FormDefinition.FormType.LEGAL),
        ]
        for code, name, ftype in forms:
            FormDefinition.objects.get_or_create(
                code=code, defaults=dict(name=name, form_type=ftype, is_active=True))
        self.stdout.write('  + تعریف ۳ فرم ثبت‌نام (فردی/گروهی/حقوقی)')

    def _seed_contact_info(self):
        from content.models import ContactInfo
        ContactInfo.objects.get_or_create(
            contact_type=ContactInfo.ContactType.EMAIL,
            defaults=dict(label='ایمیل دبیرخانه', value='contact@minabmemorial.ir',
                          sort_order=1, is_active=True))
        self.stdout.write('  + اطلاعات تماس دبیرخانه')
