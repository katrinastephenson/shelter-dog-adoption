/*=====================================================================
  STA 7719 Final Project
  Intake Characteristics and Time to Adoption for Shelter Dogs
  Upload shelter_dogs.csv to your SAS home folder.
 =====================================================================*/

ODS GRAPHICS ON;
%LET cut = 14;

PROC FORMAT;
    VALUE agef 1 = '<1 year'
               2 = '1-2 years'
               3 = '3-7 years'
               4 = '8+ years';
    VALUE yesno 0 = 'No' 1 = 'Yes';
RUN;

DATA dogs;
    INFILE '/home/u64531398/shelter_dogs.csv' DSD FIRSTOBS=2 TRUNCOVER;
    LENGTH animal_id $10 intake_date $10 outcome $20 age_group $10 sex $6
           intake_type $16 intake_condition $8 breed_group $20
           breed_detail $22 size $8 period $9;
    INPUT animal_id $ intake_date $ intake_year time adopted event_type
          outcome $ age_years age_group $ sex $ fixed intake_type $
          intake_condition $ breed_group $ mixed_breed black_coat
          breed_detail $ size $;

    IF      age_group = '<1 year'   THEN age_cat = 1;
    ELSE IF age_group = '1-2 years' THEN age_cat = 2;
    ELSE IF age_group = '3-7 years' THEN age_cat = 3;
    ELSE                                 age_cat = 4;

    age_lt1     = (age_cat = 1);
    age_3_7     = (age_cat = 3);
    age_8p      = (age_cat = 4);
    cond_inj    = (intake_condition = 'Injured');
    cond_sick   = (intake_condition = 'Sick');
    cond_oth    = (intake_condition = 'Other');
    type_owner  = (intake_type = 'Owner Surrender');
    type_public = (intake_type = 'Public Assist');
    breed_pit   = (breed_group = 'Pit bull type');
    breed_lab   = (breed_group = 'Labrador retriever');
    breed_chi   = (breed_group = 'Chihuahua');
    breed_gsd   = (breed_group = 'German shepherd');
    male        = (sex = 'Male');
    size_small  = (size = 'Small');
    size_med    = (size = 'Medium');

    IF      intake_year <= 2019 THEN period = '2013-2019';
    ELSE IF intake_year <= 2021 THEN period = '2020-2021';
    ELSE                             period = '2022-2025';
    per_2021    = (period = '2020-2021');
    per_2225    = (period = '2022-2025');

    FORMAT age_cat agef. fixed mixed_breed black_coat yesno.;
    LABEL time             = 'Days from intake'
          adopted          = 'Adopted (1=yes, 0=censored)'
          age_cat          = 'Age at intake'
          age_years        = 'Age at intake (years)'
          sex              = 'Sex'
          fixed            = 'Spayed/neutered at intake'
          intake_type      = 'Intake type'
          intake_condition = 'Intake condition'
          breed_group      = 'Breed group'
          breed_detail     = 'Breed'
          size             = 'Size (from breed)'
          period           = 'Intake period'
          mixed_breed      = 'Mixed breed'
          black_coat       = 'Black coat'
          outcome          = 'Outcome';
RUN;


/*---------------------------------------------------------------------
  1. Descriptive statistics (Table 1), by age group and overall
 ---------------------------------------------------------------------*/

PROC FREQ DATA=dogs;
    TABLES (sex fixed intake_type intake_condition breed_group size
            period mixed_breed black_coat outcome) * age_cat
           / CHISQ NOROW NOPERCENT;
    TITLE 'Table 1: Intake characteristics by age group';
RUN;

PROC FREQ DATA=dogs;
    TABLES age_cat sex fixed intake_type intake_condition breed_group size
           period mixed_breed black_coat outcome;
    TITLE 'Table 1: Intake characteristics, all dogs';
RUN;

PROC MEANS DATA=dogs N MEDIAN Q1 Q3 MAXDEC=1;
    CLASS age_cat;
    VAR age_years time;
    TITLE 'Table 1: Age and length of stay by age group';
RUN;

PROC MEANS DATA=dogs N MEDIAN Q1 Q3 MAXDEC=1;
    VAR age_years time;
    TITLE 'Table 1: Age and length of stay, all dogs';
RUN;


/*---------------------------------------------------------------------
  2. Kaplan-Meier curves and log-rank tests
 ---------------------------------------------------------------------*/

PROC LIFETEST DATA=dogs METHOD=KM NOTABLE MAXTIME=180
              PLOTS=(SURVIVAL(FAILURE ATRISK=0 TO 180 BY 30) LLS);
    TIME time*adopted(0);
    STRATA age_cat / TEST=LOGRANK;
    TITLE 'Kaplan-Meier: time to adoption by age group';
RUN;

PROC LIFETEST DATA=dogs METHOD=KM NOTABLE MAXTIME=180
              PLOTS=(SURVIVAL(FAILURE ATRISK=0 TO 180 BY 30) LLS);
    TIME time*adopted(0);
    STRATA intake_condition / TEST=LOGRANK;
    TITLE 'Kaplan-Meier: time to adoption by intake condition';
RUN;

PROC LIFETEST DATA=dogs METHOD=KM NOTABLE MAXTIME=180 PLOTS=(LLS);
    TIME time*adopted(0);
    STRATA intake_type / TEST=LOGRANK;
    TITLE 'Log-log survival: intake type';
RUN;

PROC LIFETEST DATA=dogs METHOD=KM NOTABLE MAXTIME=180 PLOTS=(LLS);
    TIME time*adopted(0);
    STRATA breed_group / TEST=LOGRANK;
    TITLE 'Log-log survival: breed group';
RUN;

PROC LIFETEST DATA=dogs METHOD=KM NOTABLE MAXTIME=180 PLOTS=(LLS);
    TIME time*adopted(0);
    STRATA period / TEST=LOGRANK;
    TITLE 'Log-log survival: intake period';
RUN;


/*---------------------------------------------------------------------
  2b. Descriptive: size and breed
 ---------------------------------------------------------------------*/

PROC FREQ DATA=dogs;
    TABLES (size breed_detail) * outcome / CHISQ NOCOL NOPERCENT;
    TITLE 'Outcome by size and by breed';
RUN;

PROC MEANS DATA=dogs N MEDIAN Q1 Q3 MAXDEC=1;
    CLASS size;
    VAR time;
    TITLE 'Length of stay by size';
RUN;

PROC MEANS DATA=dogs N MEDIAN Q1 Q3 MAXDEC=1;
    CLASS breed_detail;
    VAR time;
    TITLE 'Length of stay by breed';
RUN;

PROC LIFETEST DATA=dogs METHOD=KM NOTABLE MAXTIME=180
              PLOTS=(SURVIVAL(FAILURE ATRISK=0 TO 180 BY 30) LLS);
    TIME time*adopted(0);
    STRATA size / TEST=LOGRANK;
    TITLE 'Kaplan-Meier: time to adoption by size';
RUN;

PROC LIFETEST DATA=dogs METHOD=KM NOTABLE PLOTS=NONE;
    TIME time*adopted(0);
    STRATA breed_detail / TEST=LOGRANK;
    TITLE 'Kaplan-Meier: median time to adoption by breed';
RUN;


/*---------------------------------------------------------------------
  2c. Shape of the adoption hazard and parametric model comparison
 ---------------------------------------------------------------------*/

PROC LIFETEST DATA=dogs METHOD=LT INTERVALS=(0 TO 30 BY 1) PLOTS=(HAZARD);
    TIME time*adopted(0);
    TITLE 'Life-table estimate of the daily adoption hazard, days 0-30';
RUN;

%MACRO aft(dist);
    ODS SELECT FitStatistics;
    PROC LIFEREG DATA=dogs;
        MODEL time*adopted(0) = / DIST=&dist;
        TITLE "Parametric fit with no covariates: &dist";
    RUN;
%MEND aft;

%aft(EXPONENTIAL);
%aft(WEIBULL);
%aft(LLOGISTIC);
%aft(LNORMAL);


/*---------------------------------------------------------------------
  3. Cox proportional hazards models and model selection
 ---------------------------------------------------------------------*/

%MACRO cox(name, vars);
    ODS OUTPUT FitStatistics=fit_&name;
    PROC PHREG DATA=dogs;
        CLASS age_cat(REF='1-2 years') intake_condition(REF='Normal')
              intake_type(REF='Stray') breed_group(REF='Other')
              sex(REF='Female') size(REF='Large')
              period(REF='2013-2019') / PARAM=REF;
        MODEL time*adopted(0) = &vars / TIES=EFRON RL;
        TITLE "Cox model &name: &vars";
    RUN;
    DATA fit_&name;
        SET fit_&name;
        LENGTH model $8 covariates $120;
        model = "&name";
        covariates = "&vars";
    RUN;
%MEND cox;

%cox(M1, age_cat);
%cox(M2, age_cat intake_condition);
%cox(M3, age_cat intake_condition intake_type period breed_group sex);
%cox(M3s, age_cat intake_condition intake_type period size sex);
%cox(M3bs, age_cat intake_condition intake_type period breed_group size sex);
%cox(M4, age_cat intake_condition intake_type period breed_group sex fixed mixed_breed black_coat);
%cox(M5, age_cat intake_condition intake_type period breed_group sex fixed mixed_breed);
%cox(M5s, age_cat intake_condition intake_type period size sex fixed mixed_breed);

DATA fit_all;
    SET fit_M1 fit_M2 fit_M3 fit_M3s fit_M3bs fit_M4 fit_M5 fit_M5s;
    WHERE Criterion IN ('-2 LOG L', 'AIC');
RUN;

PROC PRINT DATA=fit_all NOOBS;
    VAR model covariates Criterion WithCovariates;
    TITLE 'Model selection: -2 log L and AIC';
RUN;

PROC TRANSPOSE DATA=fit_all(WHERE=(Criterion = '-2 LOG L'))
               OUT=lr;
    ID model;
    VAR WithCovariates;
RUN;

DATA lr;
    SET lr;
    KEEP M3 M4 M5 LR_M3_vs_M4 p_M3_vs_M4 LR_M5_vs_M4 p_M5_vs_M4;
    LR_M3_vs_M4 = M3 - M4;
    p_M3_vs_M4  = 1 - PROBCHI(LR_M3_vs_M4, 3);
    LR_M5_vs_M4 = M5 - M4;
    p_M5_vs_M4  = 1 - PROBCHI(LR_M5_vs_M4, 1);
RUN;

PROC PRINT DATA=lr NOOBS;
    FORMAT p_M3_vs_M4 p_M5_vs_M4 PVALUE6.4;
    TITLE 'Likelihood ratio tests against M4 (full): M3 (3 df) and M5 (1 df)';
RUN;


/*---------------------------------------------------------------------
  4. Proportional hazards assessment: Schoenfeld residuals
     (breed model and size model)
 ---------------------------------------------------------------------*/

%LET common = age_lt1 age_3_7 age_8p cond_inj cond_sick cond_oth
              type_owner type_public per_2021 per_2225 male
              fixed mixed_breed;
%LET r_common = r_age_lt1 r_age_3_7 r_age_8p r_cond_inj r_cond_sick r_cond_oth
                r_type_owner r_type_public r_per_2021 r_per_2225 r_male
                r_fixed r_mixed_breed;

%MACRO schoenfeld(name, vars, rvars);
    PROC PHREG DATA=dogs;
        MODEL time*adopted(0) = &common &vars / TIES=EFRON;
        OUTPUT OUT=sch_&name RESSCH=&r_common &rvars;
        TITLE "&name model with indicator variables (for Schoenfeld residuals)";
    RUN;

    PROC RANK DATA=sch_&name(WHERE=(adopted = 1)) OUT=ranked_&name TIES=MEAN;
        VAR time;
        RANKS timerank;
    RUN;

    PROC CORR DATA=ranked_&name NOSIMPLE;
        VAR &r_common &rvars;
        WITH timerank;
        TITLE "PH goodness-of-fit, &name model: Schoenfeld residuals vs ranked adoption time";
    RUN;
%MEND schoenfeld;

%schoenfeld(Breed, breed_pit breed_lab breed_chi breed_gsd,
            r_breed_pit r_breed_lab r_breed_chi r_breed_gsd);
%schoenfeld(Size, size_small size_med, r_size_small r_size_med);


/*---------------------------------------------------------------------
  5. Overall fit: Cox-Snell residuals (breed model and size model),
     stratified by intake type and intake period
 ---------------------------------------------------------------------*/

%MACRO coxsnell(name, var, ref);
    ODS EXCLUDE ALL;
    PROC PHREG DATA=dogs;
        CLASS age_cat(REF='1-2 years') intake_condition(REF='Normal')
              sex(REF='Female') &var(REF="&ref") / PARAM=REF;
        MODEL time*adopted(0) = age_cat intake_condition &var sex
                                fixed mixed_breed / TIES=EFRON;
        STRATA intake_type period;
        OUTPUT OUT=cs_&name LOGSURV=logsurv;
    RUN;

    DATA cs_&name;
        SET cs_&name;
        cres = -logsurv;
        over3 = (cres > 3);
        over5 = (cres > 5);
    RUN;

    ODS OUTPUT ProductLimitEstimates=na_&name;
    PROC LIFETEST DATA=cs_&name NELSON PLOTS=NONE;
        TIME cres*adopted(0);
    RUN;
    ODS EXCLUDE NONE;

    PROC MEANS DATA=cs_&name N MEAN SUM MAXDEC=4;
        VAR over3 over5;
        TITLE "Cox-Snell residuals, &name model: share of dogs above 3 and above 5";
    RUN;

    PROC SGPLOT DATA=na_&name NOAUTOLEGEND;
        WHERE CumHaz NE . AND cres <= 5;
        STEP X=cres Y=CumHaz;
        LINEPARM X=0 Y=0 SLOPE=1 / LINEATTRS=(PATTERN=DASH);
        XAXIS LABEL='Cox-Snell residual' MIN=0 MAX=5;
        YAXIS LABEL='Nelson-Aalen cumulative hazard' MIN=0 MAX=5;
        TITLE "Cox-Snell residual plot: &name model (residuals up to 5)";
    RUN;

    PROC SGPLOT DATA=na_&name NOAUTOLEGEND;
        WHERE CumHaz NE .;
        STEP X=cres Y=CumHaz;
        LINEPARM X=0 Y=0 SLOPE=1 / LINEATTRS=(PATTERN=DASH);
        XAXIS LABEL='Cox-Snell residual';
        YAXIS LABEL='Nelson-Aalen cumulative hazard';
        TITLE "Cox-Snell residual plot: &name model (full range)";
    RUN;
%MEND coxsnell;

%coxsnell(Breed, breed_group, Other);
%coxsnell(Size, size, Large);


/*---------------------------------------------------------------------
  6. Final models: stratified by intake type and intake period, with
     intake condition effects before and after day &cut (Heaviside functions).
     One model with breed group, one with size.
 ---------------------------------------------------------------------*/

%MACRO final(name, var, ref);
    PROC PHREG DATA=dogs;
        CLASS age_cat(REF='1-2 years') &var(REF="&ref")
              sex(REF='Female') / PARAM=REF;
        MODEL time*adopted(0) = age_cat &var sex fixed mixed_breed
                                inj_early inj_late
                                sick_early sick_late
                                oth_early oth_late / TIES=EFRON RL;
        STRATA intake_type period;
        inj_early  = cond_inj  * (time <= &cut);
        inj_late   = cond_inj  * (time >  &cut);
        sick_early = cond_sick * (time <= &cut);
        sick_late  = cond_sick * (time >  &cut);
        oth_early  = cond_oth  * (time <= &cut);
        oth_late   = cond_oth  * (time >  &cut);
        Injured: TEST inj_early  = inj_late;
        Sick:    TEST sick_early = sick_late;
        Other:   TEST oth_early  = oth_late;
        TITLE "Final &name model: stratified by intake type and period, condition effects split at day &cut";
    RUN;
%MEND final;

%final(Breed, breed_group, Other);
%final(Size, size, Large);


/*---------------------------------------------------------------------
  7. Kaplan-Meier quartiles (median time to adoption)
 ---------------------------------------------------------------------*/

ODS SELECT Quartiles;
PROC LIFETEST DATA=dogs METHOD=KM PLOTS=NONE;
    TIME time*adopted(0);
    TITLE 'Kaplan-Meier quartiles of time to adoption: all dogs';
RUN;

%MACRO kmq(var);
    ODS SELECT Quartiles;
    PROC LIFETEST DATA=dogs METHOD=KM PLOTS=NONE;
        TIME time*adopted(0);
        STRATA &var;
        TITLE "Kaplan-Meier quartiles of time to adoption by &var";
    RUN;
%MEND kmq;

%kmq(age_cat);
%kmq(intake_condition);
%kmq(intake_type);
%kmq(period);
%kmq(breed_group);
%kmq(size);
%kmq(breed_detail);

TITLE;
